import os,json,pathlib
J=[json.loads(p.read_text()) for p in sorted((pathlib.Path(os.environ['BULLETINS'])/'json').glob('*.json'))]
f=[o for o in J if not o['phy']['total'] or abs(o['phy']['somme']-o['phy']['total'])>1 or o['phy']['non_lues'] or o['illisibles'] or o['phy']['orphelins'] or o['phy']['T_sans_volume'] or not o['masi']]
print(len(J),'à revoir',len(f),'dernier',J[-1]['date'],'lignes actions',sum(len(o['actions']) for o in J))
for o in f[:25]: print(o['date'],str(o['phy'])[:230],o['illisibles'][:1])
