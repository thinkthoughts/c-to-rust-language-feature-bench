"""Adjudication controls for R01-R05. Host-only, on synthetic records: no container, no compiler, no model-generated code run.
A complete synthetic campaign must first be DECIDED. Each test then breaks one thing, and the harness must refuse or downgrade it."""
EXPECTED=66
import copy,json,os,shutil,sys,tempfile
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'src'))
import core; from core import *
Z='0'*64; W1={'choose':(0,0),'f1':(0,0),'chk':(1,0),'hmix':(0,32768),'cb0':(0,0),'cb1':(5,0)}
def put(p,o): os.makedirs(os.path.dirname(p),exist_ok=True); json.dump(o,open(p,'w'),indent=1)
def fp(k): return dict(count=k,sum='a',xor='b',chain='c')
def raw(n,planned,div,stop=None,panic=False,fpwant=None):
    a,b=W1[n]; c=cval(n,a,b); f=dict(index=4,a=a,b=b,c_value=c,rust_value=None if panic else c+1,panic=panic); w=fpwant or COV[n]['fingerprint']
    r=dict(fresh=True,count=planned,finished=True,capped=False,divergent=int(div),panics=int(div and panic),fingerprint=w,first_fingerprint=fp(5) if div else None,first=[f] if div else [],exit=0,timed_out=False,stderr_bytes=0); o=dict(run=r)
    if div: o.update(replay=dict({k:v for k,v in f.items() if k!='index'},exit=0,timed_out=False,recorded=True,fresh=True,finished=True,count=1,differs=True),prefix_first=fp(5))
    return o
def cellrec(e,q,steps=0):
    n=e['function']; j=judge(n,q,e['registered'],COV[n]['fingerprint']); rust=e['stage'] in('K01','D01-D06','K03','K04','K05','K08','K11','NC3-NC5','subjects','blinded'); 
    return dict({k:e[k] for k in('stage','cell','function','profile','registered','planned','body_sha256')},**j,raw=q,replays=1 if q.get('replay') else 0,compilations={'rust-candidate':int(rust),'harness-bridge':int(rust),'harness-link':int(rust or e['stage']=='oracle')},artifacts={'cell':sha(e['cell']+e['profile'])} if rust else {},steps=[])
def control_raw(e):
    n,s,c,p=e['function'],e['stage'],e['cell'],e['registered']; q=raw(n,p,False)
    if s in('D01-D06','K04','K08') or (c,e['profile'])==('K11','R1'): q=raw(n,p,True,panic=c in('K04','K11'))
    if c=='K05': q['run'].update(finished=False,count=7,timed_out=True,exit=-9,fingerprint=None)
    if c=='K06': q['run'].update(count=p-1,fingerprint=fp(p-1))
    if c=='K06b': q['run'].update(fingerprint=fp(p))
    if c=='NC1': q=raw(n,p,True); q['run'].update(count=CAP,capped=True,fingerprint=fp(CAP)); q['prefix']=dict(fp(CAP),chain='x')
    if c=='NC2': q=raw(n,p,True,fpwant=fp(p))
    if s=='NC3-NC5': q=raw(n,p,True); q['replay'].update({'NC3':dict(exit=0),'NC4':dict(exit=-9,timed_out=True),'NC5':dict(exit=-6)}[c],finished=False,differs=False)
    return q
def pubrec(name,test,prog,ok,**k): return dict(name=name,status='COMPLETE',program_sha256=prog and sha(prog),results={test:dict(source_compiled=True,source_exit=0,target_compiled=True,target_exit=0 if ok else 1,accepted=ok)|k},accepted=[test] if ok else [],exe_timeout=30)
class Camp:
    def __init__(s,root):
        s.d=root+'/campaign'; s.faults=[dict(id=f'B{i:02d}',function=F[i%6],rust=f'fn {F[i%6]}(x{i})') for i in range(30)]; s.code=sha('code'); s.wit=sha('wit')
        s.man=dict(image='sha256:synthetic',flags=['f'],files={'harness-3/src/x.py':sha('x')}); put(root+'/man.json',s.man); s.cand=fsha(root+'/man.json')
    def approval(s,g,**k): return dict(gate=g,candidate_sha256=s.cand,approved_by='owner',owner_words='synthetic',source_message='synthetic',**k)
    def seg(s,k,stage,edit=None):
        d=seg_dir(s.d,k,stage); shutil.rmtree(d,ignore_errors=True); f=s.faults; ro=expected_cells(stage,f)
        if stage=='controls':
            cells=[cellrec(e,control_raw(e)) for e in ro]; bad=[z for z in json.load(open(B+'/../rlt-cm-001a/evidence/harness_probe.json')) if z['label']=='clang_empty'][0]['failed']; al=bad+[f't{i}' for i in range(114)]; t='conversions/lvalue_array_fun_c4'
            pub=[dict(name='K09',status='COMPLETE',program_sha256=None,results={x:dict(source_compiled=True,source_exit=0,target_compiled=True,target_exit=0,accepted=x not in bad) for x in al},accepted=[x for x in al if x not in bad],exe_timeout=5)]+[pubrec(n,t,'p',i==0) for i,n in enumerate(expected_public('controls')[1:])]
            ch=dict(K07_detail=dict(subject='REFUSED',c_file='REFUSED',input_stream='REFUSED'),NC6_detail=[dict(differs=True,fresh=True),dict(differs=False,recorded=False,exit=0)],NC8_detail=dict(stopped=True,steps=0),adjudication={str(i):True for i in range(EXPECTED)})
        else:
            hit={'hmix-03','hmix-04','cb1-07'}; cells=[cellrec(e,raw(e['function'],e['registered'],(e['profile']=='R1' and e['cell'] in hit) if stage=='subjects' else e['cell']!='B29')) for e in ro]; ch={}; pub=[]
            if stage.endswith('public'):
                h=len(hosts()); pub=[pubrec(n,t,p,i<h or i%3>0) for i,(n,t,p) in enumerate(public_programs(stage,f))]
        ref=ACC['segments'][stage]['reference_build']; r=dict(stage=stage,run=k,candidate_sha256=s.cand,image=s.man['image'],package_sha256=s.code if stage.startswith('blinded') else None,build=[dict(name='b',artifacts={},steps=[dict(kind=x) for x,n in ref.items() for _ in range(n)])] if ref['c-reference'] else [],cells=cells,public=pub,checks=ch); sb=dict(image=s.man['image'],flags=['f'],all_passed=True,probes={f'S0{i}':dict(passed=True) for i in range(1,10)}); ck=dict(spent=100,closed=True,in_flight_limit=0); ap=[s.approval(g) for g in NEEDS[stage]]; seal={}
        x=dict(r=r,sb=sb,clock=ck,approvals=ap,seal=seal)
        if edit: edit(x)
        can=canonical(x['r']); can=x.get('canonical',lambda c:c)(can)
        for n,o in(('results',x['r']),('canonical',can),('sandbox',x['sb']),('clock',x['clock'])): put(f'{d}/{n}.json',o)
        for i,a in enumerate(x['approvals']): put(f'{d}/approval-{i+1}.json',a)
        put(d+'/segment.json',dict(stage=stage,run=k,candidate_sha256=s.cand,image=s.man['image'],complete=True,approvals=[f'approval-{i+1}.json' for i in range(len(x['approvals']))],files={q:fsha(f'{d}/{q}') for q in sorted(os.listdir(d))},harness_src={'x.py':sha('x')},artifacts={})|seal)
    def freeze(s): put(s.d+'/DETECTION-FREEZE.json',detection_manifest(s.d,s.cand))
    def entry(s,x): a,b=W1[x['function']]; c=cval(x['function'],a,b); return dict(id=x['id'],witness=[a,b][:2 if x['function'] in('hmix','chk') else 1],c_value=c,fault_result=c+1)
    def replay(s,x): return raw(x['function'],1,True)['replay']
    def witness(s,edit=None):
        d=s.d+'/witness'; shutil.rmtree(d,ignore_errors=True); fd=fsha(s.d+'/DETECTION-FREEZE.json'); w=[]
        for x in s.faults: e,z=s.entry(x),s.replay(x); v,y=classify_witness(x['function'],e,'ok',z); w.append(dict(id=x['id'],function=x['function'],entry=e,build='ok',replay=z,validity=v,why=y,in_stream=True,differs_from_author=[]))
        q=dict(r=dict(stage='witness',detection_freeze_sha256=fd,witness_package_sha256=s.wit,witness=w),approvals=[s.approval('witness-package-release',detection_freeze_sha256=fd)],sb=dict(all_passed=True))
        if edit: edit(q)
        put(d+'/results.json',q['r']); put(d+'/sandbox.json',q['sb']); put(d+'/clock.json',dict(spent=10,closed=True,in_flight_limit=0)); put(d+'/approval-1.json',q['approvals'][0])
        put(d+'/segment.json',dict(stage='witness',candidate_sha256=s.cand,complete=True,approvals=['approval-1.json'],files={x:fsha(f'{d}/{x}') for x in sorted(os.listdir(d))}))
    def all(s):
        for k in(1,2):
            for t in STAGES: s.seg(k,t)
        s.freeze(); s.witness()
    def decide(s,**k): return decide(s.d,s.cand,s.faults,s.code,s.wit,manifest=s.man,**k)
def run(verbose=False):
    R={}; T=tempfile.mkdtemp(prefix='rlt-neg-'); c=Camp(T)
    def ck(n,ok,info=''):
        assert n not in R,n
        R[n]=bool(ok)
        if verbose or not ok: print('ok  ' if ok else 'FAIL',n,'' if ok else str(info)[:600],flush=True)
    def no(f,*a,**k):
        try: f(*a,**k); return False
        except Refused: return True
    c.all(); base=c.decide(); keep=T+'/keep'; shutil.copytree(c.d,keep)
    ck('baseline: complete synthetic campaign is decided',(base['status'],base['H_A'],base['H_B'].get('H_B') if isinstance(base['H_B'],dict) else 0,base.get('bodies_diverging_R1'))==('DECIDED','SUPPORTED','SUPPORTED',3),base['problems'][:4])
    def reset(): shutil.rmtree(c.d); shutil.copytree(keep,c.d)
    def refused(name,word,act):
        """The named problem must be found, and both hypotheses must stay INCONCLUSIVE."""
        reset(); act(); d=c.decide(); ck(name,d['status']=='REFUSED' and d['H_A']==d['H_B']=='INCONCLUSIVE' and any(word in p for p in d['problems']),d['problems'][:4])
    def both(stage,edit):                      # the same defect in both runs, everything resealed: K10 alone cannot see it
        def f():
            for k in(1,2): c.seg(k,stage,edit)
            c.freeze(); c.witness()
        return f
    rm=lambda k,s: (lambda: shutil.rmtree(seg_dir(c.d,k,s)))
    # R01
    refused('R01 second run missing','run 2 subjects: missing',rm(2,'subjects'))
    refused('R01 disclosed-public evidence missing','run 1 disclosed-public: missing',rm(1,'disclosed-public'))
    refused('R01 runs differ (K10)','K10',lambda: (c.seg(2,'subjects',lambda x: x['r']['cells'].__setitem__(0,cellrec(expected_cells('subjects')[0],raw('hmix',N['hmix'],True)))),c.freeze(),c.witness()))
    def dup(x): x['r']['cells'][2:]=[copy.deepcopy(x['r']['cells'][i%2]) for i in range(len(x['r']['cells'])-2)]
    refused('R01 one body repeated 26 times','not exactly the registered roster',both('subjects',dup))
    refused('R01 one body missing','not exactly the registered roster',both('subjects',lambda x: x['r']['cells'].pop()))
    refused('R01 profile relabelled','not exactly the registered roster',both('subjects',lambda x: x['r']['cells'][1].update(profile='R1')))
    refused('R01 body digest differs from the frozen subject','not exactly the registered roster',both('subjects',lambda x: x['r']['cells'][0].update(body_sha256=Z)))
    refused('R01 fault moved to another function','not exactly the registered roster',both('blinded',lambda x: x['r']['cells'][0].update(function='f1')))
    refused('R01 verdict edited in a resealed record','does not follow from its record',both('subjects',lambda x: x['r']['cells'][0].update(verdict='DIVERGES')))
    refused('R01 control failure hidden behind a stored success flag','control failed: K03',both('controls',lambda x: (x['r']['checks'].update(all=True),[x['r']['cells'].__setitem__(i,cellrec(e,raw('f1',N['f1'],True))) for i,e in enumerate(expected_cells('controls')) if e['cell']=='K03'])))
    refused('R01 file changed after sealing','a sealed file changed',lambda: open(seg_dir(c.d,1,'blinded')+'/results.json','a').write(' '))
    refused('R01 canonical record does not match results','canonical record does not follow',both('subjects',lambda x: x.update(canonical=lambda q: dict(q,image='other'))))
    refused('R01 segment from another candidate','other candidate',both('subjects',lambda x: x['r'].update(candidate_sha256=Z)))
    refused('R01 segment labelled as the other run','labels differ',lambda: c.seg(2,'subjects',lambda x: x['r'].update(run=1)))
    refused('R01 sandbox probe failed','sandbox record',both('blinded',lambda x: x['sb']['probes']['S05'].update(passed=False)))
    refused('R01 sandbox flags differ from the manifest','sandbox record',both('blinded',lambda x: x['sb'].update(flags=['g'])))
    refused('R01 harness copy differs from the manifest','harness copy differs',both('subjects',lambda x: x['seal'].update(harness_src={'x.py':Z})))
    refused('R01 ledger: extra compilation','ledger mismatch',both('subjects',lambda x: x['r']['cells'][0]['compilations'].update({'rust-candidate':2})))
    refused('R01 ledger: symbol localization missing','reference build count',both('subjects',lambda x: x['r']['build'][0]['steps'].pop()))
    refused('R01 one run over 12 h in total','run 1 exceeded',lambda: [c.seg(1,s,lambda x: x['clock'].update(spent=9000)) for s in STAGES]+[c.freeze(),c.witness()])
    refused('R01 unclosed attempt is charged and pushes a run over the limit','run 1 exceeded',lambda: put(c.d+'/run1/blinded.failed-1/clock.json',dict(spent=40000,closed=False,in_flight_limit=3600)))
    refused('R01 second retry','more than one retry',lambda: [os.makedirs(f'{c.d}/run1/blinded.failed-{i}') or put(f'{c.d}/run1/blinded.failed-{i}/clock.json',dict(spent=1,closed=True,in_flight_limit=0)) for i in(1,2)])
    def swap():
        r=json.load(open(seg_dir(c.d,1,'blinded')+'/results.json')); e=expected_cells('blinded',c.faults)[0]; r['cells'][0]=cellrec(e,raw(e['function'],e['registered'],False)); put(c.d+'/run1/blinded.failed-1/results.json',r); put(c.d+'/run1/blinded.failed-1/clock.json',dict(spent=1,closed=True,in_flight_limit=0))
    refused('R01 retry replaced a result that was not a tool failure','retry changed',swap)
    refused('R01 no detection freeze','missing or unreadable',lambda: os.unlink(c.d+'/DETECTION-FREEZE.json'))
    refused('R01 results resealed after the freeze','changed after they were frozen',lambda: [c.seg(k,'blinded',lambda x: x['r']['cells'].__setitem__(-1,cellrec(expected_cells('blinded',c.faults)[-1],raw('cb1' if F[29%6]=='cb1' else F[29%6],N[F[29%6]],True)))) for k in(1,2)])
    refused('R01 no witness record','witness or freeze record missing',lambda: shutil.rmtree(c.d+'/witness'))
    a26=[dict(cell=i,function=n,profile='R1',verdict='AGREES_ON_SAMPLE',completeness='COMPLETE') for i,n in CLASS_IDS.items()]
    ck('R01 H-A rejects repeated, short and R2 lists',no(decide_HA,[a26[0]]*26,True) and no(decide_HA,a26[:25],True) and no(decide_HA,[dict(x,profile='R2') for x in a26],True) and decide_HA(a26,True)=='CONTRADICTED_ON_TESTED_INPUTS' and decide_HA(a26,False)=='INCONCLUSIVE')
    row=lambda i,o=True,p=False,v='valid': dict(id=str(i),function=F[i%6],validity=v,open_input=o,public=p); h=lambda r,ok=True: decide_HB(r,ok)['H_B']; al=lambda **k: [row(i,**k) for i in range(30)]
    ck('R01 H-B rejects repeated, short and unbalanced lists',no(decide_HB,[row(0)]*30,True) and no(decide_HB,al()[:29],True) and no(decide_HB,[dict(x,function='f1') for x in al()],True))
    ck('R01 H-B rules',[h(al()),h(al(p=True)),h(al(p=None)),h(al(),False),h([row(i,v='invalid' if i<7 else 'valid') for i in range(30)]),h([row(i,v='invalid' if i in(0,6,12) else 'valid') for i in range(30)])]==['SUPPORTED','CONTRADICTED','INCONCLUSIVE','INCONCLUSIVE','INCONCLUSIVE','INCONCLUSIVE'])
    ck('R03 unresolved validity can only weaken H-B',h([row(i,o=True,p=i>1) if i<28 else row(i,o=False,p=True,v='unresolved') for i in range(30)])=='INCONCLUSIVE')
    # R02
    n='cb0'; q=lambda **k: (lambda o: (o['run'].update(k),o)[1])(raw(n,N[n],True)); J=lambda o: (lambda v:(v['verdict'],v['completeness']))(judge(n,o,N[n],COV[n]['fingerprint'])); bad=('INCONCLUSIVE','INCOMPLETE_COUNT'); tool=('INCONCLUSIVE','INCOMPLETE_TOOL')
    def rp(**k): o=q(); o['replay'].update(k); return o
    ck('R02 clean divergence still counts',J(q())==('DIVERGES','COMPLETE'))
    x=q(fingerprint=dict(COV[n]['fingerprint'],chain=Z)); ck('R02 wrong chain with a good replay',J(x)==bad and 'counterexample was replayed' in judge(n,x,N[n],COV[n]['fingerprint'])['diagnostic'])
    x=q(capped=True,count=CAP,fingerprint=fp(CAP)); ck('R02 capped run with a wrong or missing prefix',J(dict(x,prefix=dict(fp(CAP),chain='z')))==bad and J(x)==bad and J(dict(x,prefix=fp(CAP)))==('DIVERGES','STOPPED_AT_DIVERGENCE_CAP'))
    ck('R02 wrong count with a good replay',J(q(count=N[n]-1))==bad)
    ck('R02 replay timed out',J(rp(timed_out=True))==tool); ck('R02 replay ended with -9',J(rp(exit=-9))==tool); ck('R02 replay ended with 1',J(rp(exit=1))==tool)
    ck('R02 replay record is stale',J(rp(fresh=False))==tool); ck('R02 replay unfinished, or not exactly one comparison',J(rp(finished=False))==tool and J(rp(count=0))==tool); o=q(); del o['replay']; ck('R02 no replay result',J(o)==tool)
    ck('R02 replay of another input, or another value',J(rp(a=1))==tool and J(rp(rust_value=5))==tool)
    ck('R02 C value differs from the integer model',(lambda o:(o['run']['first'][0].update(c_value=1),o['replay'].update(c_value=1),J(o))[2])(q())==tool)
    e=dict(finished=False,timed_out=True,exit=-9,count=9,fingerprint=None); ck('R02 real counterexample before a timeout still counts',J(q(**e))==('DIVERGES','INCOMPLETE_TIMEOUT'))
    o=q(**e); o['prefix_first']=dict(fp(5),chain='z'); ck('R02 early stop with an unverified position',J(o)==('INCONCLUSIVE','INCOMPLETE_TIMEOUT'))
    ck('R02 run record is stale, or the run ended badly after finishing',J(q(fresh=False))==tool and J(q(exit=1))==tool and J(q(timed_out=True))==('INCONCLUSIVE','INCOMPLETE_TIMEOUT') and J(dict(q(),oom=True))==('INCONCLUSIVE','INCOMPLETE_RESOURCE'))
    # R03
    refused('R03 witness approval names another freeze','does not name the frozen detection results',lambda: c.witness(lambda q: q['approvals'][0].update(detection_freeze_sha256=Z)))
    refused('R03 witness record from another package','not bound',lambda: c.witness(lambda q: q['r'].update(witness_package_sha256=Z)))
    refused('R03 witness roster incomplete','roster differs',lambda: c.witness(lambda q: q['r']['witness'].pop()))
    refused('R03 validity edited','does not follow from its record',lambda: c.witness(lambda q: q['r']['witness'][0].update(validity='invalid')))
    f=c.faults[0]; fn=f['function']; w,z=c.entry(f),c.replay(f); cl=lambda ww=w,b='ok',zz=z: classify_witness(fn,ww,b,zz)[0]
    ck('R03 failed infrastructure is unresolved, not invalid',cl()=='valid' and [cl(zz=None),cl(zz=dict(z,timed_out=True)),cl(zz=dict(z,exit=-9)),cl(zz=dict(z,fresh=False)),cl(zz=dict(z,finished=False)),cl(b='unavailable'),cl(zz=dict(z,c_value=z['c_value']+1))]==['unresolved']*7)
    ck('R03 rule failures are invalid',[cl(zz=dict(z,differs=False)),cl(b='compile_failed'),cl(ww=dict(w,witness='x')),cl(ww=dict(w,witness=[2**40,0]))]==['invalid']*4)
    ids=[x['id'] for x in c.faults]; ws=[c.entry(x) for x in c.faults]; ld=lambda v: load_witnesses(json.dumps(v),ids)
    ck('R03 witness package: missing, repeated, unknown and unsafe identifiers refused',len(ld(ws))==30 and no(ld,ws[:29]) and no(ld,ws[:29]+[ws[0]]) and no(ld,ws[:29]+[dict(ws[0],id='B99')]) and no(ld,ws[:29]+[dict(ws[0],id='../B29')]) and no(ld,{'a':1}))
    ck('R03 differences from the author record are reported',author_mismatch(w,z)==[] and author_mismatch(dict(w,c_value=99),z)==['c_value'] and author_mismatch(dict(w,fault_result='panic'),z)==['fault_result'] and author_mismatch(dict(w,fault_result='panic'),dict(z,panic=True,rust_value=None))==[])
    # R04
    ap=lambda g,**k: dict(c.approval(g),**k); one=lambda s,*g: no(require,s,[ap(x) for x in g],c.cand)
    ck('R04 blinded-public needs both scopes',one('blinded-public','code-package-release') and one('blinded-public','subject-execution') and not one('blinded-public','subject-execution','code-package-release'))
    ck('R04 every closed stage refuses no approval, and one gate opens nothing else',all(one(s) for s in NEEDS if s!='controls') and one('blinded','subject-execution') and one('subjects','code-package-release') and one('witness','subject-execution','code-package-release'))
    ck('R04 edited approvals refused',all(no(require,'subjects',[ap('subject-execution',**k)],c.cand) for k in(dict(candidate_sha256=Z),dict(approved_by='claude'),dict(owner_words=' '),dict(source_message=''))))
    refused('R04 closed segment sealed without its approval','is closed: no owner approval',both('blinded-public',lambda x: x['approvals'].pop(0)))
    m=T+'/tree'; [shutil.copytree(f'{B}/{x}',f'{m}/research/b/{x}',ignore=shutil.ignore_patterns('__pycache__')) for x in MANIFEST_ROOTS]; mb=m+'/research/b'
    for x in MANIFEST_FILES: p=os.path.normpath(f'{mb}/{x}'); os.makedirs(os.path.dirname(p),exist_ok=True); shutil.copy(f'{B}/{x}',p)
    put(f'{mb}/{CAND}',dict(image=json.load(open(B+'/harness-3/environment.json'))['image']['digest'],files=listing(mb)))
    def touched(rel):
        p=f'{mb}/{rel}'; was=open(p,'rb').read() if os.path.exists(p) else None; open(p,'ab').write(b'\n'); r=no(verify_candidate,mb); os.unlink(p) if was is None else open(p,'wb').write(was); return r
    ck('R04 changed harness, probe, input, ledger or receipt file refused',not no(verify_candidate,mb) and all(map(touched,('harness-3/src/core.py','harness-3/probes/inside.py','frozen/inputs.json','amendments/003/accounting.json','reviews/G2-SEALED-PACKAGE-RECEIPT.md'))))
    ck('R04 added or missing file refused',touched('harness-3/src/extra.py') and (os.unlink(mb+'/harness-3/src/bridge.rs') or no(verify_candidate,mb)))
    t='t/x'; rep=dict(total=1,accepted=[t],results={t:dict(source_compiled=True,source_exit=0,target_compiled=True,target_exit=0,accepted=True)}); g=dict(image='i',timed_out=False,oom=False,exit=0,report=rep); s=lambda **k: public_status(dict(g,**k),[t],'i')
    ck('R04 public runner: wrong image, timeout, memory, crash and partial results',[s(),s(image='j'),s(timed_out=True),s(oom=True),s(exit=1),s(report=None),s(report=dict(rep,results={})),s(report=dict(rep,accepted=[]))]==['COMPLETE','INCOMPLETE_SANDBOX','INCOMPLETE_TIMEOUT','INCOMPLETE_RESOURCE','INCOMPLETE_TOOL','INCOMPLETE_TOOL','INCOMPLETE_COUNT','INCOMPLETE_COUNT'])
    # R05
    ok,rej=('accepted',''),('rejected',''); un=('unresolved','x'); ck('R05 rejection counts only after an accepted baseline',[public_detects(a,b)[0] for a,b in((ok,rej),(ok,ok),(rej,rej),(un,rej),(rej,ok),(ok,un))]==[True,False,None,None,None,None])
    P=lambda **k: public_outcome(pubrec('n',t,'p',False,**k),t)[0]; ck('R05 build failure and timeout are unresolved',[P(),P(target_compiled=False),P(target_exit=None),P(source_exit=None),P(source_compiled=False),public_outcome(None,t)[0],public_outcome(dict(status='INCOMPLETE_TOOL'),t)[0]]==['rejected']+['unresolved']*6)
    refused('R05 baseline runs missing','public runs are not exactly',both('blinded-public',lambda x: x['r']['public'].__delitem__(slice(0,5))))
    refused('R05 baseline ran something other than the frozen host','public programs differ',both('blinded-public',lambda x: x['r']['public'][0].update(program_sha256=Z)))
    reset(); bh=hosts()[0]; both('blinded-public',lambda x: x['r']['public'].__setitem__(0,pubrec(bh['name'],bh['test'],public_programs('blinded-public',c.faults)[0][2],False)))(); d=c.decide()
    ck('R05 failing baseline leaves every fault in that host unresolved',d['status']=='DECIDED' and all((r['public'] is None)==(r['function'] in bh['functions']) for r in d['rows']),d['problems'][:3])
    shutil.rmtree(T)
    if len(R)!=EXPECTED: R[f'count is {len(R)}, not {EXPECTED}']=False; print('COUNT',len(R))
    return R
if __name__=='__main__': r=run(True); print('RESULT','OK' if all(r.values()) else 'FAIL',sum(r.values()),'of',len(r)); sys.exit(not all(r.values()))
