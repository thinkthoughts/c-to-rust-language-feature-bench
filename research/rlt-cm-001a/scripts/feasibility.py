# feasibility count only: which C helpers with scalar-integer signature have a same-named helper in accepted Rust
import re,glob,json,os,collections
import sys; R=sys.argv[1]+'/paper_experimental_results/'
strip=lambda s: re.sub(r'/\*.*?\*/|//[^\n]*','',s,flags=re.S)
CI=r'(?:const\s+|volatile\s+|register\s+)*(?:unsigned|signed|int|long|short|char|_Bool|t|\s)+'
def cf(s):
    o={}
    for m in re.finditer(r'(?:^|\n)\s*(?:static\s+|inline\s+|extern\s+)*((?:unsigned |signed )?(?:int|long|short|char|unsigned))\s+(\w+)\s*\(([^)]*)\)\s*\{',s):
        ps=[p.strip() for p in m[3].split(',')]
        if m[2]!='main' and ps!=['void'] and ps!=[''] and all(re.fullmatch(r'(?:const )?(?:unsigned |signed )?(?:int|long|short|char|unsigned)\s*\w*',p) for p in ps): o[m[2]]=ps
    return o
T=collections.defaultdict(lambda:[0,0,set()])
for run in ('2026-05-06T18-03-03','2026-05-10T00-24-35'):
    for f in glob.glob(f'{R}{run}/**/result.json',recursive=True):
        r=json.load(open(f)); d=os.path.dirname(f); fs=cf(strip(open(d+'/source.c').read()))
        if not fs: continue
        for x in r['samples']:
            if not x['match']: continue
            s=strip(open(f"{d}/sample_{x['sample_index']:03d}/target.rs").read())
            for n,ps in fs.items():
                T[r['test_name'],n,tuple(ps)][1]+=1
                m=re.search(r'\bfn\s+'+n+r'\s*\(([^)]*)\)\s*->\s*([iu](?:8|16|32|64)|bool)',s)
                if m and all(re.fullmatch(r'\s*(mut )?\w+\s*:\s*[iu](8|16|32|64)\s*',q) for q in m[1].split(',') if q.strip()) and len([q for q in m[1].split(',') if q.strip()])==len(ps): T[r['test_name'],n,tuple(ps)][0]+=1; T[r['test_name'],n,tuple(ps)][2].add(' '.join(s[m.start():m.start()+600].split()).split(' fn ')[0])
tot=0
for k,v in sorted(T.items()): print(k,f'extractable {v[0]}/{v[1]} accepted; distinct~{len(v[2])}'); tot+=v[0]
print('total',tot,'tests',len({k[0] for k,v in T.items() if v[0]}))
