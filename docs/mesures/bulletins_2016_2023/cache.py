import os,sys,json,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent))
from multiprocessing import Pool
from lire import lire
B=pathlib.Path(os.environ['BULLETINS'])
def f(p):
    c=B/'json'/(p.stem+'.json')
    if c.exists(): return 0
    try: c.write_text(json.dumps(lire(p),ensure_ascii=False)); return 1
    except Exception as e: print('ECHEC',p.stem,repr(e)[:100]); return 0
if __name__=='__main__':
    (B/'json').mkdir(exist_ok=True)
    with Pool(int(sys.argv[1])) as q: print(sum(q.map(f,sorted((B/'pdf').glob('*.pdf')))))
