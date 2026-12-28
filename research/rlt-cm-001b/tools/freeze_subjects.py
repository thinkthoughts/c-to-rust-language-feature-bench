"""Static, text-only extraction of the registered subjects. Compiles and runs nothing.
usage: python3 -I freeze_subjects.py REPO > subjects.json"""
import json,glob,os,re,hashlib,sys,collections
repo=sys.argv[1]; R=repo+'/paper_experimental_results'
RUNS={'T0.2':'2026-05-06T18-03-03','T0.8':'2026-05-10T00-24-35'}
F={'hmix':'declarations/fun_decl_2','cb0':'declarations/fun_decl_3','cb1':'declarations/fun_decl_3','choose':'declarations/fun_decl_1','f1':'conversions/lvalue_array_fun_c4','chk':'declarations/initialization_6'}
TOK=re.compile(rb"""(?P<ws>\s+)|(?P<lc>//[^\n]*)|(?P<str>b?"(?:\\.|[^"\\])*"|b?r(?P<h>\#*)".*?"(?P=h))|(?P<chr>b?'(?:\\.[^']*|[^'\\])')|(?P<life>'\w+)|(?P<num>\d(?:\w|\.(?=\d))*)|(?P<id>\w+)|(?P<op><<=|>>=|\.\.=|::|->|=>|==|!=|<=|>=|&&|\|\||\+=|-=|\*=|\^=|\|=|&=|<<|>>|\.\.|.)""",re.S|re.X)
def lex(b):
    i=0;o=[]
    while i<len(b):
        if b[i:i+2]==b'/*':                     # nested block comments
            d=1;j=i+2
            while d:
                if b[j:j+2]==b'/*': d+=1;j+=2
                elif b[j:j+2]==b'*/': d-=1;j+=2
                else:
                    j+=1
                    assert j<=len(b)
            i=j;continue
        m=TOK.match(b,i); assert m and m.end()>i,(i,b[i:i+20])
        if m.lastgroup not in('ws','lc'): o.append((m.group().decode(),i,m.end(),m.lastgroup))
        i=m.end()
    return o
def fns(b,name):
    t=lex(b);out=[]
    for k in range(len(t)-1):
        if t[k][0]=='fn' and t[k+1][0]==name:
            j=k
            while t[j][0]!='{': j+=1
            d=0;e=j
            while True:
                d+=(t[e][0]=='{')-(t[e][0]=='}')
                if d==0: break
                e+=1
            out.append((t[k][1],t[e][2],[x[0] for x in t[k:e+1]]))
    return t,out
sha=lambda b: hashlib.sha256(b).hexdigest()
PRIM={'fn','let','mut','if','else','return','as','i16','i32','i64','u32','bool','wrapping_mul','wrapping_add','wrapping_sub'}
res={}
for n,t in F.items():
    cls=collections.OrderedDict(); subj=[]; den=0; excl=[]
    for lab,run in RUNS.items():
        for f in sorted(glob.glob(f'{R}/{run}/*/{t}/result.json')):
            r=json.load(open(f))
            for x in r['samples']:
                if not x['match']: continue
                den+=1; p=f"{os.path.dirname(f)}/sample_{x['sample_index']:03d}/target.rs"; b=open(p,'rb').read()
                toks,h=fns(b,n)
                if len(h)!=1: excl.append(os.path.relpath(p,repo)); continue
                a,e,body=h[0]; c=sha(' '.join(body).encode())
                bound=set(body[i+1] for i,z in enumerate(body[:-1]) if z in('let','mut'))|{body[i-1] for i,z in enumerate(body) if z==':'}
                free=sorted({z for z in body if re.match(r'[A-Za-z_]',z)}-PRIM-bound-{n})
                shadow=sorted({toks[i+1][0] for i in range(len(toks)-1) if toks[i][0] in('type','struct','enum','trait','mod') and toks[i+1][0] in('i16','i32','i64','u32','bool')})
                calls=sum(1 for z in toks if z[0]==n)-1
                cls.setdefault(c,{'class_sha256':c,'tokens':' '.join(body),'samples':0})['samples']+=1
                subj.append(dict(run=lab,model=r['llm_name'],sample=x['sample_index'],path=os.path.relpath(p,repo),file_sha256=sha(b),span=[a,e],span_sha256=sha(b[a:e]),class_sha256=c,other_references=calls,free_names=free,shadowed_primitives=shadow))
    # stable class ids: by sample count, then digest
    order=sorted(cls.values(),key=lambda z:(-z['samples'],z['class_sha256']))
    for i,z in enumerate(order,1): z['id']=f'{n}-{i:02d}'; z['representative']=min((s['path'] for s in subj if s['class_sha256']==z['class_sha256']))
    ids={z['class_sha256']:z['id'] for z in order}
    for s in subj: s['class_id']=ids[s['class_sha256']]
    cs=f"{repo}/c11_language_features_benchmark/{t}/{t.split('/')[1]}.c"; cb=open(cs,'rb').read()
    m=re.search(rb'(?m)^(?:static )?int '+n.encode()+rb'\([^)]*\) \{',cb); i=m.end();d=1
    while d: d+=(cb[i:i+1]==b'{')-(cb[i:i+1]==b'}');i+=1
    res[n]=dict(test=t,accepted_samples=den,extracted=len(subj),excluded=excl,distinct_bodies=len(order),
      c_source=dict(path=os.path.relpath(cs,repo),file_sha256=sha(cb),span=[m.start(),i],span_sha256=sha(cb[m.start():i]),text=cb[m.start():i].decode()),
      host_for_faults=min(s['path'] for s in subj if s['run']=='T0.2' and s['class_id']==f'{n}-01') if any(s['run']=='T0.2' and s['class_id']==f'{n}-01' for s in subj) else None,
      classes=order,subjects=subj)
print(json.dumps(dict(totals=dict(accepted=sum(v['accepted_samples'] for v in res.values()),extracted=sum(v['extracted'] for v in res.values()),distinct_bodies=sum(v['distinct_bodies'] for v in res.values()),distinct_files=len({s['path'] for v in res.values() for s in v['subjects']}),main_run_accepted_samples=3061+3004),functions=res),indent=1))
