import sys; sys.path.insert(0,__import__('os').path.dirname(__file__) or '.'); import mesurer as m, pandas as pd, numpy as np, json, collections as C
J=m.charger(); log={}; S0=m.series(J,log); masi=pd.Series({pd.Timestamp(o['date']):o['masi'][0] for o in J}); masi=pd.concat([masi,m.cs._masi()[lambda s:s.index>'2023-12-29']]).sort_index()
R=m.raccorder(S0,log); p=m.panneau(R,masi,log)
# relecture indépendante : cours bruts d'un ISIN, 60 lignes cotables plus loin
L=C.defaultdict(list)
for o in J:
    for i,a in o['actions'].items():
        if a['st']!='S' and a['c']: L[(a['nom'])].append((o['date'],a['c'],a['b'] or a['c'],a['vn'],a['nb'],a['div'] and a['div'][2],o['masi'][0]))
ent,_,_=m.entites(J); L=C.defaultdict(list)
for o in J:
    for i,a in o['actions'].items():
        if a['st']!='S' and a['c']: L[ent[i]].append((o['date'],a['c'],a['b'] or a['c'],a['vn'],a['nb'],a['div'] and a['div'][2],o['masi'][0],a['ref']))
cle={}
for e,s in S0.items(): cle[(s.nom.iloc[-1])]=e
rng=np.random.default_rng(535); ok=0;n=0;ko=[]
q=p[(p.date<'2023-09-01')&p.a60.notna()&p.tous]; idx=rng.choice(len(q),4000,replace=False)
for z in idx:
    w=q.iloc[z]; l=L[cle[R[w.t].nom.iloc[0]]]; d=str(w.date)[:10]
    k=next((i for i,x in enumerate(l) if x[0]==d),None)
    if k is None or k+60>=len(l) or k<200: continue
    f=l[k-199:k+61]
    if len({(x[3],x[4]) for x in f})>1 or len({x[5] for x in l[k:k+61]})>1: continue
    if any(y[7] and abs(y[7]/x[1]-1)>.0005 for x,y in zip(l[k:k+60],l[k+1:k+61])): continue
    c=[x[1] for x in l[k-199:k+1]]; r=l[k+60][1]/l[k][1]-1; a=r-(l[k+60][6]/l[k][6]-1); ma=lambda n:sum(c[-n:])/n
    lo=min(x[2] for x in l[k-89:k+1]); b=c[-1]<ma(200) and ma(50)<ma(200); g=(c[-1]>ma(200) and ma(50)>ma(200) and c[-1]/ma(20)-1<=-.03, b, b and c[-1]<=1.05*lo)
    n+=1; e=abs(a-w.a60)<1e-6 and g==(bool(w.pullback),bool(w.baisse),bool(w.baisse_bas)); ok+=e
    if not e: ko.append((w.t,d,round(a-w.a60,4),g,bool(w.pullback),bool(w.baisse),bool(w.baisse_bas)))
print('relus',n,'identiques',ok); print(ko[:12])
sus=C.Counter(a['nom'] for o in J for a in o['actions'].values() if a['st']=='S'); print('titres suspendus',len(sus))
last={}
for o in J:
    for i,a in o['actions'].items(): last[i]=(o['date'],a['nom'])
print('ISIN disparus',sorted(v for v in last.values() if v[0]<'2023-12-29'))
