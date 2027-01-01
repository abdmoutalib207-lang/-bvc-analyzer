"""Lecteur des anciens bulletins de la cote : actions + MASI. Une ligne illisible est comptée, jamais devinée."""
import re,subprocess,sys,json,pathlib
N=r'\d{1,3}(?: \d{3})*(?:,\d+)?'; V=rf'(?:{N}|[\u00ad\u2010-\u2015-])'
ISIN=re.compile(r'\b(MA\d{10}|[A-Z]{2}[A-Z0-9]{9}\d)\b')
DROITE=re.compile(rf'^(?P<nom>.*?)\s+(?P<ouv>{V})\s+(?P<clo>{V})\s+(?P<haut>{V})\s+(?P<bas>{V})\s+(?P<st>[A-Z]{{1,3}})\b')
GAUCHE=re.compile(rf'(?P<ref>{N})?\s+(?P<dref>\d\d/\d\d/\d\d)\s+(?P<suiv>{N})?\s*$')
TETE=re.compile(rf'^\s*(?P<nb>\d{{1,3}}(?: \d{{3}})*)\s+(?P<vn>\d{{1,4}})\s')
DIV=re.compile(rf'(?P<m>{N})\s+(?P<ex>(?:19|20)\d\d)\s+(?P<d>\d\d/\d\d/\d\d)')
PHY=re.compile(rf'^\s*(?P<nom>\S.*?)\s{{2,}}(?P<p>\d{{1,3}}(?: \d{{3}})*(?:,\d+)?)\s{{2,}}(?P<q>\d{{1,3}}(?: \d{{3}})*)\s{{2,}}(?P<v>\d{{1,3}}(?: \d{{3}})*(?:,\d+)?)\s{{2,}}(?P<k>\d[\d ]*)\s*$')
HDR=re.compile(rf'^\s*(?P<nom>[^\d\s].*?)\s{{2,}}(?P<q>\d{{1,3}}(?: \d{{3}})*)\s{{2,}}(?P<v>\d{{1,3}}(?: \d{{3}})*(?:,\d+)?)\s{{2,}}\d[\d ]*\s*$')
TOT=re.compile(rf'^\s*ACTIONS\s{{2,}}(?P<q>\d[\d ]*?)\s{{2,}}(?P<v>\d{{1,3}}(?: \d{{3}})*,\d\d)\s{{2,}}\d')
def cle(x):
    import unicodedata
    x=unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().upper()
    return re.sub(r'[^A-Z0-9]','',x)
def physionomie(t):
    """Montant du marché central par valeur ; (montants, somme, total imprimé, lignes non lues)."""
    m={};tot=None;zone=None;marche=None;rate=0;phy=False
    for l in t.split('\n'):
        u=l.strip()
        if 'PHYSIONOMIE DES TRANSACTIONS' in u: phy=True; zone_avant=zone; continue
        if not phy or not u: continue
        h=None if PHY.match(l) else HDR.match(l)
        if h or re.match(r'(MARCHE|BLOC|TRANSFERT|APPORT|INTRODUCTION|OFFRE|TOTAL G)',u):
            nm=(h['nom'].strip() if h else u)
            if nm=='ACTIONS':
                if marche=='MC': zone='A'; tot=tot or n(h['v'])
                continue
            if h and re.match(r'(DROITS|OBLIGATIONS|BONS|TITRES DE|OPC|FONDS)',nm): zone='X'; continue
            marche='MC' if nm.startswith('MARCHE CENTRAL') else 'X'; zone='X'; continue
        if zone!='A': continue
        r=PHY.match(l)
        if r: k=cle(r['nom']); a=m.setdefault(k,[0,0]); a[0]+=n(r['q']); a[1]+=n(r['v'])
        elif re.search(r'\d(,\d+)?\s{2,}\d',l): rate+=1
    return m,round(sum(a[1] for a in m.values()),2),tot,rate
def n(x):
    if x is None or not re.match(r'\d',x): return None
    return float(x.replace(' ','').replace(',','.'))
def jj(x): return f'20{x[6:]}-{x[3:5]}-{x[:2]}'
def lire(pdf):
    t=subprocess.run(['pdftotext','-layout',str(pdf),'-'],capture_output=True,text=True).stdout.replace('\u00a0',' ').replace('\u202f',' ')
    m=re.search(r'S.ance du\s+(\d\d)/(\d\d)/(\d{4})',t); num=re.search(r'cote N°\s*(\d+)',t)
    o={'date':m and f'{m[3]}-{m[2]}-{m[1]}','num':num and int(num[1]),'masi':None,'actions':{},'illisibles':[]}
    t2=re.sub(r'[\u00ad\u2010-\u2015\u2212](?=\d)','-',t)
    mm=re.search(rf'^\s*MASI(?:®)?\s{{2,}}({N})\s+(-?[\d ]+,\d+|-?\d+)\s*%\s+(-?[\d ]+,\d+|-?\d+)\s*%',t2,re.M)
    if mm: o['masi']=[n(mm[1]),float(mm[2].replace(',','.').replace(' ','')),float(mm[3].replace(',','.').replace(' ',''))]
    phy,som,tot,rate=physionomie(t); o['phy']={'somme':som,'total':tot,'non_lues':rate}
    sec=None;der=None;avant=''
    for l in t.split('\n'):
        u=l.strip()
        if re.fullmatch(r'(MARCHE [A-Z ]*- ?)?ACTIONS.*',u,re.I) and len(u)<60: sec='A'
        elif re.search(r'OBLIGATI|DROITS|CREANCE|BLOC|OPCI|TITRES DE|TRANSFERT|FONDS|RECAPITULATIF|VOLUME|CAPITALISATION',u) and not ISIN.search(l) and len(u)<90: sec=None
        i=ISIN.search(l)
        if sec=='A' and not i and re.fullmatch(r"[A-Za-z][A-Za-z .'&-]{3,38}",u) and len(l)-len(l.lstrip())>70: avant=u
        if sec=='A' and not i and der and u and not re.search(r'\d{2}',u) and len(u)<40 and len(l)-len(l.lstrip())>70 and not re.search(r'Principal|Développement|Croissance|Alternatif',u,re.I): der['nom']+=' '+u; der=None; continue
        if sec!='A' or not i: continue
        g,d=l[:i.start()],l[i.end():]
        r=DROITE.match(d); q=GAUCHE.search(g); h=TETE.match(g); dv=DIV.search(g)
        if r and re.match(r'(1L|2L|DA|DS|DPS)\s',r['nom'].strip()): o['droits']=o.get('droits',0)+1; continue
        if not r or not q or not h: o['illisibles'].append(l.strip()[:200]); continue
        der=o['actions'][i[1]]={'nom':r['nom'].strip() or avant,'nb':n(h['nb']),'vn':n(h['vn']),'div':dv and [n(dv['m']),int(dv['ex']),jj(dv['d'])],
          'ref':n(q['ref']),'dref':jj(q['dref']),'suiv':n(q['suiv']),'o':n(r['ouv']),'c':n(r['clo']),'h':n(r['haut']),'b':n(r['bas']),'st':r['st']}
    K={i:cle(a['nom']) for i,a in o['actions'].items()}; o['phy']['orphelins']=0
    for k,(q,v) in phy.items():
        c=[i for i,x in K.items() if x==k] or [i for i,x in K.items() if x and (x.startswith(k) or k.startswith(x))] or [i for i,x in K.items() if len(x)>7 and x in k]
        if len(c)==1: a=o['actions'][c[0]]; a['q']=a.get('q',0)+q; a['v']=round(a.get('v',0)+v,2)
        else: o['phy']['orphelins']+=1; o['phy'].setdefault('noms',[]).append(k)
    o['phy']['T_sans_volume']=[a['nom'] for a in o['actions'].values() if a['st']=='T' and not a.get('v')]
    return o
if __name__=='__main__':
    for p in sys.argv[1:]:
        o=lire(p); st={}
        for a in o['actions'].values(): st[a['st']]=st.get(a['st'],0)+1
        print(pathlib.Path(p).stem,o['date'],o['num'],'MASI',o['masi'],'titres',len(o['actions']),st,'illisibles',len(o['illisibles']),'phy',o['phy'])
        for x in o['illisibles'][:3]: print('   !',x[:190])
