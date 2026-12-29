"""Adjudication controls for R01-R08. Host-only, on synthetic records: no container, no compiler, no model-generated code run.
A complete synthetic campaign must first be DECIDED. Each test then breaks one thing, and the harness must refuse or downgrade it."""
EXPECTED=124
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
def capped(o):
    f=o['run']['first'][0]; o['run'].update(count=CAP,capped=True,divergent=CAP,panics=CAP if f['panic'] else 0,fingerprint=fp(CAP),first=[dict(f,index=4+i) for i in range(3)]); return o
def probes(image):
    """Smallest observations that satisfy the nine probe rules."""
    N_,Y=dict(ok=False),dict(ok=True); k=('setuid0','chown','mount','new_user_namespace'); p={}
    p['S01']=(dict(dns=N_,tcp=N_,metadata=N_,interfaces=['lo']),dict(dns=Y,tcp=Y,metadata=Y,interfaces=['lo'])); p['S02']=(dict(writes={'/':N_},overwrite_input=N_,root_mount_options='ro,x',input_mount_options='ro,x',writable_dirs=['/scratch']),dict(writes={'/':Y},overwrite_input=Y))
    p['S03']=(dict(found=[],direct=N_),dict(found=['/root/c'],direct=Y)); p['S04']=tuple(dict(compile_time=v,run_time=v,python=v,proc_environ_hits=h) for v,h in(('ABSENT',0),('leak',1))); p['S05']=(dict(host_marker_seen=False,sockets=[],socket_files=[]),dict(host_marker_seen=True,sockets=['s'],socket_files=[]))
    p['S06']=(dict({x:N_ for x in k},uid=10001,caps=dict(CapEff='0000'),no_new_privs='1',seccomp='2',setuid_binary_effective_uid='10001'),dict(as_root={x:Y for x in k},without_no_new_privileges=dict(setuid_binary_effective_uid='0')))
    p['S07']=(dict(processes=dict(stopped_by='e',started=250),memory=dict(oom=True,last='mib 4000'),scratch=dict(stopped_by='e',written_mib=2048),time=dict(timed_out=True,wall=60),cpu=dict(average_cores=2)),dict(processes=dict(started=400),memory=dict(allocated_mib=5120),scratch=dict(written_mib=2600),time=dict(spun_seconds=5),cpu=dict(average_cores=4)))
    p['S08']=(dict(up=N_,inside_scratch=Y),dict(up=Y,inside_scratch=Y)); p['S09']=(dict(running=[image],recorded=image),dict(other_image_running='sha256:other',exit=0,recorded=image))
    return copy.deepcopy({i:dict(sandbox=a,control=b,passed=True) for i,(a,b) in p.items()})
TIMES=dict(started='2026-01-01T00:00:00+00:00',ended='2026-01-01T01:00:00+00:00')
def sbox(m): return dict(image=m['image'],flags=list(m['flags']),utc='2026-01-01T00:01:00+00:00',all_passed=True,probes=probes(m['image']))
def files(d,q):
    os.makedirs(d,exist_ok=True)
    for n,t in q.items(): open(f'{d}/{n}','wb').write(t if isinstance(t,bytes) else t.encode())
def cellrec(e,q,steps=0):
    n=e['function']; j=judge(n,q,e['registered'],COV[n]['fingerprint']); rust=e['stage'] in('K01','D01-D06','K03','K04','K05','K08','K11','NC3-NC5','subjects','blinded'); 
    kinds=['rust-candidate','harness-bridge','harness-link']*rust+['harness-link']*(e['stage']=='oracle')+['replay-rust']*bool(q.get('replay'))
    return dict({k:e[k] for k in('stage','cell','function','profile','registered','planned','body_sha256')},**j,raw=q,replays=1 if q.get('replay') else 0,compilations={'rust-candidate':int(rust),'harness-bridge':int(rust),'harness-link':int(rust or e['stage']=='oracle')},artifacts={'cell':sha(e['cell']+e['profile'])} if rust else {},steps=[dict(kind=x) for x in kinds])
def control_raw(e):
    n,s,c,p=e['function'],e['stage'],e['cell'],e['registered']; q=raw(n,p,False)
    if s in('D01-D06','K04','K08') or (c,e['profile'])==('K11','R1'): q=raw(n,p,True,panic=c in('K04','K11'))
    if c=='K05': q['run'].update(finished=False,count=7,timed_out=True,exit=-9,fingerprint=None)
    if c=='K06': q['run'].update(count=p-1,fingerprint=fp(p-1))
    if c=='K06b': q['run'].update(fingerprint=fp(p))
    if c=='NC1': q=capped(raw(n,p,True)); q['prefix']=dict(fp(CAP),chain='x')
    if c=='NC2': q=raw(n,p,True,fpwant=fp(p))
    if s=='NC3-NC5': q=raw(n,p,True); q['replay'].update({'NC3':dict(exit=0),'NC4':dict(exit=-9,timed_out=True),'NC5':dict(exit=-6)}[c],finished=False,differs=False)
    return q
def pubrec(name,test,prog,ok,**k): return dict(name=name,status='COMPLETE',program_sha256=prog and sha(prog),results={test:dict(source_compiled=True,source_exit=0,target_compiled=True,target_exit=0 if ok else 1,accepted=ok)|k},accepted=[test] if ok else [],exe_timeout=30)
class Camp:
    def __init__(s,root):
        s.d=root+'/campaign'; s.src={'x.py':'x'}; s.refs={x:x for x in sorted(REF_NAMES)}; s.faults=[dict(id=f'B{i:02d}',function=F[i%6],rust=f'fn {F[i%6]}(x{i})') for i in range(30)]; s.code=sha('code'); s.wit=sha('wit')
        s.man=dict(image='sha256:synthetic',flags=['f'],files={'harness-4/src/x.py':sha('x')}); put(root+'/man.json',s.man); s.cand=fsha(root+'/man.json')
    def approval(s,g,**k): return dict(gate=g,candidate_sha256=s.cand,approved_by='owner',owner_words='synthetic',source_message='synthetic',**k)
    def seg(s,k,stage,edit=None):
        d=seg_dir(s.d,k,stage); shutil.rmtree(d,ignore_errors=True); f=s.faults; ro=expected_cells(stage,f)
        if stage=='controls':
            cells=[cellrec(e,control_raw(e)) for e in ro]; bad=[z for z in json.load(open(B+'/../rlt-cm-001a/evidence/harness_probe.json')) if z['label']=='clang_empty'][0]['failed']; al=bad+[f't{i}' for i in range(114)]; t='conversions/lvalue_array_fun_c4'
            pub=[dict(name='K09',status='COMPLETE',program_sha256=None,results={x:dict(source_compiled=True,source_exit=0,target_compiled=True,target_exit=0,accepted=x not in bad) for x in al},accepted=sorted(x for x in al if x not in bad),exe_timeout=5)]+[pubrec(n,t,'p',i==0) for i,n in enumerate(expected_public('controls')[1:])]
            ch=dict(K07_detail=dict(subject='REFUSED',c_file='REFUSED',input_stream='REFUSED'),NC6_detail=[raw('cb0',1,True)['replay'],dict(differs=False,recorded=False,exit=0)],NC8_detail=dict(stopped=True,steps=0),adjudication={str(i):True for i in range(EXPECTED)})
        else:
            hit={'hmix-03','hmix-04','cb1-07'}; cells=[cellrec(e,raw(e['function'],e['registered'],(e['profile']=='R1' and e['cell'] in hit) if stage=='subjects' else e['cell']!='B29')) for e in ro]; ch={}; pub=[]
            if stage.endswith('public'):
                h=len(hosts()); pub=[pubrec(n,t,p,i<h or i%3>0) for i,(n,t,p) in enumerate(public_programs(stage,f))]
        ref=ACC['segments'][stage]['reference_build']; r=dict(stage=stage,run=k,candidate_sha256=s.cand,image=s.man['image'],package_sha256=s.code if stage.startswith('blinded') else None,build=[dict(name='b',artifacts={x:sha(t) for x,t in s.refs.items()},steps=[dict(kind=x) for x,n in ref.items() for _ in range(n)])] if ref['c-reference'] else [],cells=cells,public=pub,checks=ch); sb=sbox(s.man); ck=dict(spent=100,closed=True,in_flight_limit=0); ap=[s.approval(g) for g in NEEDS[stage]]; seal={}
        x=dict(r=r,sb=sb,clock=ck,approvals=ap,seal=seal)
        if edit: edit(x)
        can=canonical(x['r']); can=x.get('canonical',lambda c:c)(can)
        for n,o in(('results',x['r']),('canonical',can),('sandbox',x['sb']),('clock',x['clock'])): put(f'{d}/{n}.json',o)
        for i,a in enumerate(x['approvals']): put(f'{d}/approval-{i+1}.json',a)
        rec={x for z in r['build'] for x in z['artifacts']}; art={x:s.refs[x] for x in rec}|{f"{z['cell']}.{z['profile']}.cell":z['cell']+z['profile'] for z in x['r']['cells'] if z['artifacts']}; art=x.get('files',lambda a:a)(art); files(d+'/harness-src',s.src); files(d+'/artifacts',art); names=[q for q in sorted(os.listdir(d)) if q.endswith('.json')]
        put(d+'/segment.json',dict(stage=stage,run=k,**TIMES,candidate_sha256=s.cand,image=s.man['image'],complete=True,approvals=[f'approval-{i+1}.json' for i in range(len(x['approvals']))],files={q:fsha(f'{d}/{q}') for q in names},harness_src={n:sha(t) for n,t in s.src.items()},artifacts={n:sha(t) for n,t in art.items()})|seal)
    def freeze(s): put(s.d+'/DETECTION-FREEZE.json',detection_manifest(s.d,s.cand))
    def entry(s,x): a,b=W1[x['function']]; c=cval(x['function'],a,b); return dict(id=x['id'],witness=[a,b][:2 if x['function'] in('hmix','chk') else 1],c_value=c,fault_result=c+1)
    def replay(s,x): return raw(x['function'],1,True)['replay']
    def items(s): return [s.entry(x) for x in s.faults]
    def witness(s,edit=None):
        d=s.d+'/witness'; shutil.rmtree(d,ignore_errors=True); fd=fsha(s.d+'/DETECTION-FREEZE.json'); w=[]
        for x in s.faults: e,z=s.entry(x),s.replay(x); v,y=classify_witness(x['function'],e,'ok',z); w.append(dict(id=x['id'],function=x['function'],entry=e,build='ok',program_sha256=sha(x['id']+'R1'),replay=z,validity=v,why=y,in_stream=True,differs_from_author=[]))
        q=dict(r=dict(stage='witness',candidate_sha256=s.cand,image=s.man['image'],detection_freeze_sha256=fd,witness_package_sha256=s.wit,witness=w),approvals=[s.approval('witness-package-release',detection_freeze_sha256=fd)],sb=sbox(s.man),seal={},files={x['id']+'.R1.cell':x['id']+'R1' for x in s.faults},src={'x.py':'x'})
        if edit: edit(q)
        put(d+'/results.json',q['r']); put(d+'/sandbox.json',q['sb']); put(d+'/clock.json',dict(spent=10,closed=True,in_flight_limit=0)); [put(f'{d}/approval-{i+1}.json',a) for i,a in enumerate(q['approvals'])]; names=sorted(os.listdir(d)); files(d+'/harness-src',q['src']); files(d+'/artifacts',q['files'])
        put(d+'/segment.json',dict(stage='witness',run=0,image=s.man['image'],**TIMES,candidate_sha256=s.cand,complete=True,approvals=[f'approval-{i+1}.json' for i in range(len(q['approvals']))],files={x:fsha(f'{d}/{x}') for x in names},harness_src={x:sha(t) for x,t in q['src'].items()},artifacts={x:sha(t) for x,t in q['files'].items()})|q['seal'])
    def all(s):
        for k in(1,2):
            for t in STAGES: s.seg(k,t)
        s.freeze(); s.witness()
    def decide(s): return decide(s.d,s.cand,s.faults,s.code,s.items(),s.wit,lambda n,a,b: True,manifest=s.man)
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
    refused('R01 sandbox probe failed','sandbox record',both('blinded',lambda x: x['sb']['probes']['S05']['sandbox'].update(host_marker_seen=True)))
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
    x=capped(q()); ck('R02 capped run with a wrong or missing prefix',J(dict(x,prefix=dict(fp(CAP),chain='z')))==bad and J(x)==bad and J(dict(x,prefix=fp(CAP)))==('DIVERGES','STOPPED_AT_DIVERGENCE_CAP'))
    ck('R02 wrong count with a good replay',J(q(count=N[n]-1,fingerprint=fp(N[n]-1)))==bad)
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
    f=c.faults[0]; fn=f['function']; w,z=c.entry(f),c.replay(f); cl=lambda ww=w,b='ok',zz=z,fn=fn: classify_witness(fn,ww,b,zz)[0]
    ck('R03 failed infrastructure is unresolved, not invalid',cl()=='valid' and [cl(zz=None),cl(zz=dict(z,timed_out=True)),cl(zz=dict(z,exit=-9)),cl(zz=dict(z,fresh=False)),cl(zz=dict(z,finished=False)),cl(b='unavailable'),cl(zz=dict(z,c_value=z['c_value']+1))]==['unresolved']*7)
    ck('R03 rule failures are invalid',[cl(zz=dict(z,differs=False,rust_value=z['c_value'])),cl(b='compile_failed'),cl(ww=dict(w,witness='x')),cl(ww=dict(w,witness=[2**40,0]))]==['invalid']*4)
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
    put(f'{mb}/{CAND}',dict(image=json.load(open(B+'/harness-4/environment.json'))['image']['digest'],files=listing(mb)))
    def touched(rel):
        p=f'{mb}/{rel}'; was=open(p,'rb').read() if os.path.exists(p) else None; open(p,'ab').write(b'\n'); r=no(verify_candidate,mb); os.unlink(p) if was is None else open(p,'wb').write(was); return r
    ck('R04 changed harness, probe, input, ledger or receipt file refused',not no(verify_candidate,mb) and all(map(touched,('harness-4/src/core.py','harness-4/probes/inside.py','frozen/inputs.json','amendments/004/accounting.json','amendments/003/accounting.json','reviews/G2-SEALED-PACKAGE-RECEIPT.md'))))
    ck('R04 added or missing file refused',touched('harness-4/src/extra.py') and (os.unlink(mb+'/harness-4/src/bridge.rs') or no(verify_candidate,mb)))
    t='t/x'; rep=dict(total=1,accepted=[t],results={t:dict(source_compiled=True,source_exit=0,target_compiled=True,target_exit=0,accepted=True)}); g=dict(image='i',timed_out=False,oom=False,exit=0,report=rep); s=lambda **k: public_status(dict(g,**k),[t],'i')
    ck('R04 public runner: wrong image, timeout, memory, crash and partial results',[s(),s(image='j'),s(timed_out=True),s(oom=True),s(exit=1),s(report=None),s(report=dict(rep,results={})),s(report=dict(rep,accepted=[]))]==['COMPLETE','INCOMPLETE_SANDBOX','INCOMPLETE_TIMEOUT','INCOMPLETE_RESOURCE','INCOMPLETE_TOOL','INCOMPLETE_TOOL','INCOMPLETE_COUNT','INCOMPLETE_COUNT'])
    # R05
    ok,rej=('accepted',''),('rejected',''); un=('unresolved','x'); ck('R05 rejection counts only after an accepted baseline',[public_detects(a,b)[0] for a,b in((ok,rej),(ok,ok),(rej,rej),(un,rej),(rej,ok),(ok,un))]==[True,False,None,None,None,None])
    P=lambda **k: public_outcome(pubrec('n',t,'p',False,**k),t)[0]; ck('R05 build failure and timeout are unresolved',[P(),P(target_compiled=False),P(target_exit=None),P(source_exit=None),P(source_compiled=False),public_outcome(None,t)[0],public_outcome(dict(status='INCOMPLETE_TOOL'),t)[0]]==['rejected']+['unresolved']*6)
    refused('R05 baseline runs missing','public runs are not exactly',both('blinded-public',lambda x: x['r']['public'].__delitem__(slice(0,5))))
    refused('R05 baseline ran something other than the frozen host','public programs differ',both('blinded-public',lambda x: x['r']['public'][0].update(program_sha256=Z)))
    reset(); bh=hosts()[0]; both('blinded-public',lambda x: x['r']['public'].__setitem__(0,pubrec(bh['name'],bh['test'],public_programs('blinded-public',c.faults)[0][2],False)))(); d=c.decide()
    ck('R05 failing baseline leaves every fault in that host unresolved',d['status']=='DECIDED' and all((r['public'] is None)==(r['function'] in bh['functions']) for r in d['rows']),d['problems'][:3])
    # R06: what is on disk must be what was sealed, in both runs and in the witness step, whenever it is read
    S1=lambda k,s,f: f'{seg_dir(c.d,k,s)}/{f}'; W_=lambda f: f'{c.d}/witness/{f}'; wr=lambda p,t='changed': open(p,'w').write(t)
    for k,s,f in((1,'subjects','hmix-01.R1.cell'),(2,'blinded','B07.R2.cell'),(1,'controls','cb0.C1.o'),(2,'controls','driver_rust.o')): refused(f'R06 executable changed after the freeze: run {k} {s} {f}','a sealed artifact changed',lambda: wr(S1(k,s,'artifacts/'+f)))
    for k in(1,2): refused(f'R06 harness copy changed after the freeze: run {k}','a sealed harness copy changed',lambda: wr(S1(k,'blinded-public','harness-src/x.py')))
    refused('R06 executable missing','a sealed artifact changed',lambda: os.unlink(S1(2,'subjects','artifacts/f1-01.R1.cell'))); refused('R06 executable added','a sealed artifact changed',lambda: wr(S1(1,'subjects','artifacts/extra.cell')))
    refused('R06 harness file missing','a sealed harness copy changed',lambda: os.unlink(S1(1,'controls','harness-src/x.py'))); refused('R06 harness file added','a sealed harness copy changed',lambda: wr(S1(1,'controls','harness-src/json.py')))
    refused('R06 record added beside the sealed ones','a sealed file changed',lambda: wr(S1(2,'disclosed-public','note.txt'))); refused('R06 empty directory added','a sealed file changed',lambda: os.mkdir(S1(2,'disclosed-public','x')))
    def link(): p=S1(1,'subjects','artifacts/hmix-01.R1.cell'); shutil.copy(p,T+'/same'); os.unlink(p); os.symlink(T+'/same',p)
    refused('R06 executable replaced by a link to the same bytes','a sealed artifact changed',link)
    refused('R06 changed executable resealed without its record','do not match the recorded executables',both('subjects',lambda x: x.update(files=lambda a: dict(a,**{'hmix-01.R1.cell':'other'}))))
    refused('R06 executable left out of record and seal','is not recorded',both('subjects',lambda x: x['r']['cells'][0].update(artifacts={})))
    refused('R06 reference object left out of record and seal','not the registered set',both('subjects',lambda x: x['r']['build'][0]['artifacts'].pop('f1.C1.o')))
    refused('R06 C reference builds differ between segments','C reference builds differ',both('subjects',lambda x: (x['r']['build'][0]['artifacts'].update({'f1.C1.o':sha('other')}),x.update(files=lambda a: dict(a,**{'f1.C1.o':'other'})))))
    refused('R06 witness program changed','witness: a sealed artifact changed',lambda: wr(W_('artifacts/B03.R1.cell'))); refused('R06 witness harness copy changed','witness: a sealed harness copy changed',lambda: wr(W_('harness-src/x.py')))
    refused('R06 witness program missing or added','witness: a sealed artifact changed',lambda: os.rename(W_('artifacts/B03.R1.cell'),W_('artifacts/B99.R1.cell'))); refused('R06 witness record added','witness: a sealed file changed',lambda: wr(W_('note.txt')))
    refused('R06 witness program differs from the frozen build, resealed','do not match the recorded executables',lambda: c.witness(lambda q: q['files'].update({'B03.R1.cell':'other'})))
    def failed(): put(c.d+'/run1/blinded.failed-1/clock.json',dict(spent=1,closed=True,in_flight_limit=0)); c.freeze(); c.witness()
    reset(); failed(); ck('R06 one recorded failed attempt is allowed',c.decide()['status']=='DECIDED',c.decide()['problems'][:3]); refused('R06 failed attempt changed after the freeze','changed after they were frozen',lambda: (failed(),wr(c.d+'/run1/blinded.failed-1/results.txt')))
    refused('R06 stray file in the campaign','something that no stage wrote',lambda: wr(c.d+'/run2/note.txt'))
    # R07: the witness sandbox gets the same full check as every segment
    wsb=lambda f: (lambda: c.witness(lambda q: f(q['sb'])))
    for n_,w_,f in(('wrong image','image or flags differ',lambda b: b.update(image='wrong')),('wrong flags','image or flags differ',lambda b: b.update(flags=['wrong'])),('failed probe under a success flag','probe S01 did not pass',lambda b: b['probes']['S01'].update(passed=False)),('only one probe','not exactly the nine probes',lambda b: b.update(probes={'S01':b['probes']['S01']})),
      ('extra probe','not exactly the nine probes',lambda b: b['probes'].update(S10={})),('network reachable under a success flag','probe S01 did not pass',lambda b: b['probes']['S01']['sandbox']['tcp'].update(ok=True)),('control container detected nothing','probe S08 did not pass',lambda b: b['probes']['S08']['control']['up'].update(ok=False)),('other image was running','probe S09 did not pass',lambda b: b['probes']['S09']['sandbox'].update(running=['sha256:other'])),
      ('probe without observations','probe S06 did not pass',lambda b: b['probes']['S06'].pop('sandbox')),('taken at another time','not taken during this segment',lambda b: b.update(utc='2025-01-01T00:00:00+00:00')),('not marked as passed','not marked as passed',lambda b: b.update(all_passed=False))): refused('R07 witness sandbox: '+n_,'witness: sandbox record: '+w_,wsb(f))
    refused('R07 segment sandbox: network reachable under a success flag','probe S01 did not pass',both('blinded',lambda x: x['sb']['probes']['S01']['sandbox']['dns'].update(ok=True)))
    refused('R07 witness step in another image','witness: image differs',lambda: c.witness(lambda q: q['r'].update(image='wrong'))); refused('R07 witness step of another candidate','not bound',lambda: c.witness(lambda q: q['seal'].update(candidate_sha256=Z)))
    refused('R07 witness harness copy is not the candidate','harness copy differs from the manifest',lambda: c.witness(lambda q: q['src'].update({'x.py':'y'})))
    def unsealed(): p=W_('segment.json'); s=json.load(open(p)); s['files'].pop('approval-1.json'); put(p,s)
    refused('R07 witness approval not sealed','approval not sealed',unsealed); refused('R07 witness approval missing, or more than one','needs exactly one approval',lambda: c.witness(lambda q: q['approvals'].append(q['approvals'][0]))); refused('R07 witness clock not closed','clock not closed',lambda: c.witness() or put(W_('clock.json'),dict(spent=1,closed=False,in_flight_limit=0)))
    # R08: difference is derived from the values; flags and bookkeeping must agree with them
    i=c.faults[0]['id']; we=lambda f: (lambda: c.witness(lambda q: f(q['r']['witness'][0]))); z=c.replay(c.faults[0]); same=dict(z,rust_value=z['c_value'])
    refused('R08 equal values recorded as a valid witness','does not follow from its record',we(lambda w: w['replay'].update(rust_value=w['replay']['c_value'])))
    refused('R08 panic with a value recorded as a valid witness','does not follow from its record',we(lambda w: w['replay'].update(panic=True)))
    ck('R08 records that contradict themselves are unresolved',[cl(zz=x) for x in(same,dict(z,differs=False),dict(z,panic=True),dict(z,rust_value=None),dict(same,panic=True,differs=True),dict(z,rust_value=str(z['rust_value'])),dict(z,rust_value=True),dict(z,rust_value=2**40),dict(z,differs=1),dict(z,panic=0))]==['unresolved']*10)
    ck('R08 records that are stale, unfinished or abnormal are unresolved',[cl(zz=dict(z,**x)) for x in(dict(fresh=False),dict(recorded=False),dict(finished=False),dict(count=0),dict(count=2),dict(count=True),dict(exit=1),dict(exit=None),dict(timed_out=True),dict(timed_out=None),dict(a=z['a']+1))]==['unresolved']*11)
    ck('R08 consistent records keep valid and invalid apart',cl()=='valid' and cl(zz=dict(z,panic=True,rust_value=None))=='valid' and cl(zz=dict(same,differs=False))=='invalid')
    refused('R08 witness build state edited','differs from the frozen detection results',we(lambda w: w.update(build='compile_failed',replay=None,validity='invalid',why='fault does not compile under R1')))
    refused('R08 witness program digest edited','differs from the frozen detection results',we(lambda w: w.update(program_sha256=Z))); refused('R08 witness entry differs from the package','differs from the package',we(lambda w: w['entry'].update(fault_result=w['entry']['fault_result']+1,note='x')))
    refused('R08 stream position edited','stream position',we(lambda w: w.update(in_stream=False))); refused('R08 author comparison edited','author comparison',we(lambda w: w.update(differs_from_author=['c_value'])))
    def lost(w): v,y=classify_witness(w['function'],w['entry'],'ok',None); w.update(replay=None,validity=v,why=y)
    reset(); we(lost)(); d=c.decide(); ck('R08 a lost replay stays unresolved and the campaign can still be decided',d['status']=='DECIDED' and d['rows'][0]['validity']=='unresolved' and d['H_B']['unresolved_validity']==1,d['problems'][:3])
    # the same mistake elsewhere: a stored flag or tally trusted over the values beside it
    J8=lambda **k: (lambda o: (o['run'].update(k),J(o))[1])(raw('cb0',N['cb0'],True)); f0=raw('cb0',1,True)['run']['first'][0]; eq=dict(f0,rust_value=f0['c_value'])
    ck('R08 detection: equal values listed as a divergence do not count',J8(first=[eq])==tool and J(dict(q(),replay=dict(q()['replay'],rust_value=f0['c_value'])))==tool and J(rp(differs=False))==tool)
    ck('R08 detection: tallies that do not fit the record do not count',[J8(divergent=2),J8(panics=2),J8(first=[]),J8(first_fingerprint=None),J8(divergent=0),J8(first=[dict(f0,index=N['cb0'])]),J8(capped=True),J8(divergent=True)]==[tool]*8)
    refused('R08 stored compile and replay tallies edited','do not follow from its steps',both('subjects',lambda x: x['r']['cells'][0].update(replays=1)))
    refused('R08 public result accepted with unequal exit codes','contradicts itself',both('blinded-public',lambda x: x['r']['public'][0]['results'][bh['test']].update(target_exit=1)))
    shutil.rmtree(T)
    if len(R)!=EXPECTED: R[f'count is {len(R)}, not {EXPECTED}']=False; print('COUNT',len(R))
    return R
if __name__=='__main__': r=run(True); print('RESULT','OK' if all(r.values()) else 'FAIL',sum(r.values()),'of',len(r)); sys.exit(not all(r.values()))
