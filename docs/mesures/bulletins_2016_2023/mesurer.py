"""Fréquences à 60 séances, oct. 2016 → aujourd'hui : bulletins de la cote puis nos bougies.

RÈGLES FIXÉES LE 01/01/2027 À 13:50 UTC, AVANT TOUT RÉSULTAT
 - 2016-10 → 2023-12 : bulletins ; à partir du 2024-01-01 : nos bougies (raccord au facteur constant mesuré
   d'octobre à décembre 2023 ; pas de facteur constant à 0,2 % près = pas de raccord, compté).
 - Une séance suspendue (S) n'est pas une ligne. Une séance sans échange (NT) garde le cours du bulletin et v = 0.
 - Référence du jour ≠ clôture précédente de plus de 0,5 % :
     dividende si l'écart = le montant imprimé au bulletin (à 1 % du cours), détaché à ±10 jours ;
     division/attribution si le nombre de titres ou le nominal change dans le même rapport (à 1 %) dans les 120 séances ;
     les deux à la fois si leur combinaison tombe juste ; sinon INEXPLIQUÉ : la série est coupée là, et c'est compté.
     AJOUT du 01/01/2027 14 h 33 UTC, toujours avant tout résultat : référence BAISSÉE d'une séance à la suivante (écart
     d'une seule séance, 12 % au plus), sans changement de titres ni de nominal = distribution détachée (exceptionnelle
     ou acompte), pour le montant exact de la baisse. Les 36 cas ont été lus un par un. Reprise après suspension = coupure.
 - Mêmes définitions que le moteur : rolling 200/50/20 en séances, repli = c>MA200, MA50>MA200, c ≤ 0,97 MA20 ;
   baisse = c<MA200 et MA50<MA200 ; près du plus bas = baisse et c ≤ 1,05 × plus bas des 90 séances ;
   montant médian 60 séances (min 10) ; liquides = au-dessus du 1er tiers, seuil calculé par période ;
   marché en hausse = MASI > MA200 et plus de 50 % des titres liquides au-dessus de leur MA200 ;
   dédoublonnage 28 jours par titre, dans chaque régime ; séance échangée exigée ;
   alpha = rendement dividendes compris du titre − variation du MASI (indice de cours), comme calibrage_signaux.
 - Périodes : 2017-2019, 2020-2022, depuis 2023, tout. Aucun réglage ensuite.
Sort des comptes et des pourcentages, jamais un cours.
"""
import os,sys,json,pathlib,collections as C
R=str(pathlib.Path(__file__).resolve().parents[3]); sys.path[:0]=[R,R+'/pipeline']
import numpy as np, pandas as pd
import calibrage_regime as cr, calibrage_signaux as cs
from frequences import wilson
from volumes_lisibles import en_titres
B=pathlib.Path(os.environ['BULLETINS'])/'json'
def charger():
    return [o for o in (json.loads(p.read_text()) for p in sorted(B.glob('*.json'))) if o['date']]
def cle(x):
    import unicodedata,re; return re.sub(r'[^A-Z0-9]','',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().upper())
def entites(J):
    """ISIN → entité : un ISIN qui disparaît et un autre qui apparaît le même jour, même nom (ou même référence et même capital)."""
    vu={};ent={};liens=[]
    prem,der={},{}
    for k,o in enumerate(J):
        for i,a in o['actions'].items(): prem.setdefault(i,k); der[i]=k; vu.setdefault(i,{}); vu[i]['d']=a; vu[i].setdefault('p',a)
    for i in sorted(prem,key=prem.get):
        c=[x for x in der if x!=i and 0<prem[i]-der[x]<=3 and prem[i]>0]
        m=[x for x in c if cle(vu[x]['d']['nom'])[:8]==cle(vu[i]['p']['nom'])[:8]] or [x for x in c if vu[x]['d']['nb'] and abs(vu[x]['d']['nb']*vu[x]['d']['vn']/(vu[i]['p']['nb']*vu[i]['p']['vn'])-1)<1e-6]
        ent[i]=ent[m[0]] if len(m)==1 else i
        if len(m)==1: liens.append((J[prem[i]]['date'],vu[m[0]]['d']['nom'],vu[i]['p']['nom']))
    return ent,liens,{i:(J[prem[i]]['date'],J[der[i]]['date'],vu[i]['d']['nom']) for i in prem}
def series(J,log):
    ent,liens,_=entites(J); log['liens']=liens; L=C.defaultdict(list)
    for k,o in enumerate(J):
        for i,a in o['actions'].items():
            if a['st']!='S' and a['c']: L[ent[i]].append(dict(a,d=o['date'],k=k))
    out={}; log['evts']=C.Counter(); log['inexpliques']=[]; log['splits']=[]
    for e,x in L.items():
        seg=0; fac=np.ones(len(x)); div=np.zeros(len(x)); sg=np.zeros(len(x),int)
        vus=set()
        for j in range(1,len(x)):
            a,p=x[j],x[j-1]
            if a['ref'] and abs(a['ref']/p['c']-1)>.005:
                f=a['ref']/p['c']; cap=None
                rat={p['nb']/y['nb'] for y in x[j:j+120] if y['nb']!=p['nb']}|{y['vn']/p['vn'] for y in x[j:j+120] if y['vn']!=p['vn']}
                D=[y['div'] for y in x[j:j+12] if y['div'] and abs((pd.Timestamp(y['div'][2])-pd.Timestamp(a['d'])).days)<=10]
                mt={q[0] for q in D}
                if any(abs(p['c']-m-a['ref'])/p['c']<.01 for m in mt):
                    m=min(mt,key=lambda m:abs(p['c']-m-a['ref'])); div[j]=m; log['evts']['dividende']+=1
                elif any(abs(f/r-1)<.01 for r in rat):
                    fac[j]=min(rat,key=lambda r:abs(f/r-1)); log['evts']['division/attribution']+=1; log['splits'].append((a['d'],a['nom'],round(fac[j],4)))
                elif any(abs(((p['c']-m)*r)/a['ref']-1)<.01 or abs((p['c']*r-m)/a['ref']-1)<.01 for m in mt for r in rat):
                    m,r=min(((m,r) for m in mt for r in rat),key=lambda t:min(abs((p['c']-t[0])*t[1]/a['ref']-1),abs((p['c']*t[1]-t[0])/a['ref']-1))); fac[j]=r; div[j]=max(p['c']*r-a['ref'],0); log['evts']['les deux']+=1; log['splits'].append((a['d'],a['nom'],round(r,4)))
                elif a['k']-p['k']==1 and -.12<=f-1<0: div[j]=p['c']-a['ref']; log['evts']['distribution lue à la référence']+=1; log.setdefault('distributions',[]).append((a['d'],a['nom'],round(p['c']-a['ref'],2)))
                else: seg+=1; log['evts']['inexpliqué']+=1; log['inexpliques'].append((a['d'],a['nom'],round(100*(f-1),1),a['k']-p['k']))
            sg[j]=seg
        # facteur cumulé vers l'arrière : les cours d'avant une division sont ramenés à l'échelle d'après
        cum=np.ones(len(x))
        for j in range(len(x)-2,-1,-1): cum[j]=cum[j+1]*fac[j+1]
        df=pd.DataFrame({'date':pd.to_datetime([y['d'] for y in x]),'c':[y['c'] for y in x],'l':[y['b'] or y['c'] for y in x],'m':[y.get('v') or 0 for y in x],'div':div,'seg':sg})
        df['c']*=cum; df['l']*=cum; df['div']*=cum; df['nom']=x[-1]['nom']; out[e]=df
    return out
def bougies(t):
    b=json.loads((pathlib.Path(R)/'pipeline/candles'/f'{t}.json').read_text())
    df=pd.DataFrame({'date':pd.to_datetime([y['d'] for y in b]),'c':[float(y['c']) for y in b],'l':[float(y['l']) for y in b],'v':[float(y['v'] or 0) for y in b]})
    df['m']=np.where(np.array(en_titres(t,b)),df.c*df.v,0.0); df['div']=0.0
    for e in cs._dividendes().get(t,[]):
        k=df.index[df.date>=pd.Timestamp(e['detachement'])]
        if len(k): df.loc[k[0],'div']+=e['montant_ajuste_split']
    return df
def raccorder(S,log):
    """Chaque série du bulletin trouve sa bougie par l'égalité des cours d'oct.-déc. 2023, à un facteur constant."""
    T={p.stem:bougies(p.stem) for p in sorted((pathlib.Path(R)/'pipeline/candles').glob('*.json')) if len(json.loads(p.read_text()))>60 and p.stem!='TGC'}  # TGC = alias, copie exacte de TGCC
    pris={}; log['ecarts2023']=C.Counter(); log['non_raccordes']=[]; res={}
    cand={}
    for e,s in S.items():
        a=s[(s.date>='2023-10-04')&(s.date<='2023-12-29')&(s.m>0)].set_index('date').c; best=None
        for t,b in T.items():
            z=(b.set_index('date').c.reindex(a.index)/a).dropna()
            if len(z)<3: continue
            med=z.median(); q=((z/med-1).abs()<.002).mean()
            lis=min((abs(med/r-1) for r in (1,.1,.2,.5,.05,.25,.04,.02,.01)))
            if q>.8 and (best is None or (lis<.003,q,len(z))>best[:3]): best=(lis<.003,q,len(z),t,med)
        cand[e]=best
    for e,b in sorted(cand.items(),key=lambda x:-(x[1][1] if x[1] else 0)):
        s=S[e]
        if b and b[3] not in pris:
            t,f=b[3],b[4]; f=1.0 if abs(f-1)<.003 else f; pris[t]=e; z=T[t]
            j=z.merge(s,on='date',suffixes=('','_b')); j=j[(j.date<='2023-12-29')&(j.m_b>0)]
            log['ecarts2023']['comparés']+=len(j); log['ecarts2023']['écart>0,2%']+=int(((j.c/(j.c_b*f)-1).abs()>.002).sum())
            s=s[s.date<='2023-12-29'].copy(); s[['c','l','div']]*=f; n=z[z.date>='2024-01-01'].copy(); n['seg']=s.seg.iloc[-1]; n['nom']=s.nom.iloc[-1]
            res[t]=pd.concat([s,n],ignore_index=True)
        else:
            res[e]=s; log['non_raccordes'].append((s.nom.iloc[-1],str(s.date.iloc[-1])[:10]))
    for t in T:
        if t not in pris: z=T[t].copy(); z['seg']=0; z['nom']=t; res[t]=z; log.setdefault('bougies_seules',[]).append(t)
    return res
def panneau(S,masi,log):
    out=[]; log['saut>10,5%']=[]
    for t,s in S.items():
        for g,x in s.groupby('seg'):
            x=x.sort_values('date').reset_index(drop=True); c=x.c; r=c/c.shift(1)-1
            for d,v in zip(x.date[r.abs()>.105],r[r.abs()>.105]): log['saut>10,5%'].append((str(d)[:10],x.nom[0],round(100*v,1)))
            tr=((c+x['div'])/c.shift(1)).fillna(1.).cumprod(); m=pd.Series(masi.reindex(x.date).values)
            ma20,ma50,ma200=c.rolling(20).mean(),c.rolling(50).mean(),c.rolling(200).mean()
            f=pd.DataFrame({'date':x.date,'t':t,'traite':x.m>0,'dist_ma200':c/ma200-1})
            f['tous']=ma200.notna(); f['pullback']=(c>ma200)&(ma50>ma200)&(c/ma20-1<=-.03); f['baisse']=(c<ma200)&(ma50<ma200)
            f['baisse_bas']=f.baisse&(c<=1.05*x.l.rolling(90).min())
            f['montant_median']=x.m.where(x.m>0).rolling(60,min_periods=10).median()
            f['r60']=tr.shift(-60)/tr-1; f['a60']=f.r60-(m.shift(-60)/m-1); f['fin_serie']=f.r60.isna(); out.append(f)
    return pd.concat(out,ignore_index=True)
PER={'2017-2019':('2016-10-01','2019-12-31'),'2020-2022':('2020-01-01','2022-12-31'),'depuis 2023':('2023-01-01','2099-01-01')}
def regimes(p,masi):
    o=cr._masi; cr._masi=lambda:masi
    try: return cr.regimes(p)
    finally: cr._masi=o
def boot(e,n=2000):
    """Intervalle par tirage de trimestres entiers : les cas d'un même trimestre ne sont pas indépendants."""
    g=e.groupby(e.date.dt.to_period('Q')).a60.agg(k=lambda s:(s>0).sum(),n='count'); rng=np.random.default_rng(20270101)
    if len(g)<4: return None
    z=rng.integers(0,len(g),(n,len(g))); q=g.k.values[z].sum(1)/g.n.values[z].sum(1); return [round(100*float(v)) for v in np.percentile(q,[2.5,97.5])]
def mesurer(p,masi):
    L=[]
    for per,(a,b) in PER.items():
        q=p[(p.date>=a)&(p.date<=b)&p.traite].copy(); s=q.montant_median.quantile(1/3)
        q['liquidite']=np.where(q.montant_median>=s,'ok','basse'); q=q.join(regimes(q,masi),on='date'); q['per']=per; L.append(q)
    q=pd.concat(L); q=q[(q.liquidite!='basse')&q.tous]; res={}; ma=masi.rolling(200).mean(); q=q[q.date.isin(ma.index[ma.notna()])]
    for etat in (False,True):
        for x in ('tous','pullback','baisse','baisse_bas'):
            e=pd.concat([cr._dedup(q[(q.per==per)&(q.tendance==etat)],x) for per in PER])
            for per in (*PER,'tout'):
                y=e if per=='tout' else e[e.per==per]; perdus=int(y.a60.isna().sum()); y=y[y.a60.notna()]; n=len(y); k=int((y.a60>0).sum()); h=int((y.r60>0).sum())
                w=[round(100*v) for v in wilson(k,n)] if n else None
                res[f"{'hausse' if etat else 'pas en hausse'}|{x}|{per}"]=dict(k=k,n=n,pct=round(100*k/n,1) if n else None,wilson=w,trimestres=boot(y) if n else None,titres=int(y.t.nunique()),plus_haut=round(100*h/n,1) if n else None,sans_suite=perdus)
    jours=q.drop_duplicates('date').groupby('per').tendance.agg(['size','mean']).round(3).to_dict('index')
    return res,jours
def main():
    log={}; J=charger(); S=series(J,log); 
    masi=pd.Series({pd.Timestamp(o['date']):o['masi'][0] for o in J if o['masi'] and o['date']<='2023-12-29'}); masi=pd.concat([masi,cs._masi()[lambda s:s.index>'2023-12-29']]).sort_index()
    S=raccorder(S,log); p=panneau(S,masi,log); res,jours=mesurer(p,masi)
    json.dump({'res':res,'jours':jours,'log':{k:(dict(v) if isinstance(v,C.Counter) else v) for k,v in log.items()}},open(B.parent/'resultats.json','w'),ensure_ascii=False,indent=1,default=str)
    if '--log' in sys.argv:
        for k,v in log.items(): print(k,len(v),v if isinstance(v,C.Counter) else v[:60])
    else:
        print(jours); [print(k,v) for k,v in res.items()]
if __name__=='__main__': main()
