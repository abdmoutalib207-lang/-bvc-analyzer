"""Écart signal − ensemble des titres, même régime et même période, avec intervalle par tirage de trimestres entiers.
Ajouté APRÈS la première lecture des résultats : aucune règle changée, seul l'intervalle de l'écart est nouveau."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import mesurer as m, pandas as pd, numpy as np
J=m.charger(); log={}; S=m.series(J,log); masi=pd.Series({pd.Timestamp(o['date']):o['masi'][0] for o in J}); masi=pd.concat([masi,m.cs._masi()[lambda s:s.index>'2023-12-29']]).sort_index()
p=m.panneau(m.raccorder(S,log),masi,log); L=[]
for per,(a,b) in m.PER.items():
    q=p[(p.date>=a)&(p.date<=b)&p.traite].copy(); s=q.montant_median.quantile(1/3); q['liquidite']=np.where(q.montant_median>=s,'ok','basse'); q=q.join(m.regimes(q,masi),on='date'); q['per']=per; L.append(q)
ma=masi.rolling(200).mean(); q=pd.concat(L); q=q[(q.liquidite!='basse')&q.tous&q.date.isin(ma.index[ma.notna()])]; rng=np.random.default_rng(20270101)
for etat in (True,False):
    E={x:pd.concat([m.cr._dedup(q[(q.per==per)&(q.tendance==etat)],x) for per in m.PER]).dropna(subset=['a60']) for x in ('tous','pullback','baisse','baisse_bas')}
    for x in ('pullback','baisse','baisse_bas'):
        for per in (*m.PER,'tout'):
            f=lambda e:(e if per=='tout' else e[e.per==per]).assign(g=lambda d:d.a60>0,Q=lambda d:d.date.dt.to_period('Q')).groupby('Q').g.agg(['sum','count'])
            A,B=f(E[x]),f(E['tous']); A=A.reindex(B.index,fill_value=0); z=rng.integers(0,len(B),(4000,len(B)))
            g=lambda T:T['sum'].values[z].sum(1)/np.maximum(T['count'].values[z].sum(1),1); d=100*(g(A)-g(B)); d=d[A['count'].values[z].sum(1)>0]
            print('hausse' if etat else 'pas en hausse',x,per,'écart',round(100*(A['sum'].sum()/A['count'].sum()-B['sum'].sum()/B['count'].sum()),1),'IC95',[round(float(v),1) for v in np.percentile(d,[2.5,97.5])],'trimestres',len(B))
