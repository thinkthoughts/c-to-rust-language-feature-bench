"""RLT-CM-001B harness, candidate 3.
 harness.py calibrate RUN_DIR --streams S                                 K01 only, before the freeze
 harness.py segment STAGE --campaign C --run 1|2 --streams S [--approval F ...] [--code-package P] [--retry]
 harness.py freeze-detection --campaign C --code-package P                after both runs of all five segments
 harness.py witness --campaign C --streams S --approval F --code-package P --witness-package W
STAGE: controls (open), subjects, disclosed-public, blinded, blinded-public (each closed until every scope it needs has an owner approval)."""
import argparse,base64,datetime,io,json,os,shutil,struct,subprocess,sys,tarfile,tempfile,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import sandbox as S; from core import *
now=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
RAW=('run','replay','prefix','prefix_first','stopped','oom','outer_timeout','sandbox_lost')
class Run:
    """One segment. All work passes through job() or public(): both check the sandbox, the running image and the remaining time."""
    def __init__(s,d,streams,stage,k=0,cand=None,budget=LIMITS['run'],before=0):
        s.d=os.path.abspath(d); s.st=os.path.abspath(streams); s.art=s.d+'/artifacts'; s.t0=time.time(); s.start=now(); s.budget=budget; s.stage=stage; s.k=k; s.cand=cand; s.before=before
        os.makedirs(s.art); os.chmod(s.art,0o755); os.chmod(s.d,0o755); s.cells=[]; s.build=[]; s.pub=[]; s.checks={}; s.ok=False; s.approvals=[]; s.package=None; s.clock(0)
        s.src=s.d+'/harness-src'; shutil.copytree(H+'/src',s.src,ignore=shutil.ignore_patterns('__pycache__')); s.image=S.pins()['image']['digest']
        for n in F:
            if INP[n]['kind']=='sampled' and any(fsha(f'{s.st}/{n}.{x}.bin')!=INP[n][x+'_sha256'] for x in('boundary','sample')): raise SystemExit('REFUSED: input stream digest '+n)
    def spent(s): return time.time()-s.t0
    def left(s): return s.budget-s.spent()
    def clock(s,inflight,closed=False): json.dump(dict(started=s.start,updated=now(),spent=round(s.spent(),1),in_flight_limit=round(inflight),closed=closed,budget=round(s.budget,1),spent_before=round(s.before,1)),open(s.d+'/clock.json','w'),indent=1)
    def verify_sandbox(s):
        p=s.d+'/sandbox.json'; s.clock(600); r=subprocess.run([sys.executable,'-I',H+'/probes/verify_sandbox.py',p]); q=json.load(open(p)) if os.path.exists(p) else {}
        s.ok=r.returncode==0 and q.get('all_passed') is True and q.get('image')==s.image and q.get('flags')==S.flags() and q.get('boot_id')==open('/proc/sys/kernel/random/boot_id').read().strip(); s.clock(0)
        if not s.ok: raise SystemExit('INCOMPLETE_SANDBOX: no candidate was opened')
    def container(s,cmd,mounts,payload,limit):
        s.clock(limit); r=S.run(cmd,mounts=mounts,stdin=json.dumps(payload).encode(),timeout=limit); s.clock(0); return r
    def job(s,j,streams=True,art=True):
        if not s.ok: return dict(sandbox_lost='sandbox not verified in this segment')
        if s.left()<=0: return dict(stopped='not started: cumulative time limit')
        cell=max(1,min(LIMITS['cell'],s.left())); m=[(s.src,'/harness'),*([(s.st,'/input')] if streams else []),*([(s.art,'/art')] if art else [])]
        r=s.container(['python3','-I','/harness/incell.py'],m,dict(j,cell_seconds=cell,compile_seconds=LIMITS['compile']),cell+90)
        if r['image']!=s.image: return dict(sandbox_lost='running image differs from the pin')
        try: o=json.loads(r['out'].strip().split('\n')[-1])
        except Exception: o=dict(steps=[],artifacts={},stopped='',container_error=r['err'][-500:])
        o.update(outer_timeout=r['timed_out'],oom=r['oom'],container_wall=r['wall']); return o
    def save(s,o,prefix=''):
        for n,a in (o.get('artifacts') or {}).items():
            b=base64.b64decode(a.pop('b64')); assert sha(b)==a['sha256']; q=f'{s.art}/{prefix}{n}'; open(q,'wb').write(b); os.chmod(q,0o755)
    def streams(s,n): return [f'/input/{n}.boundary.bin',f'/input/{n}.sample.bin'] if INP[n]['kind']=='sampled' else []
    def expect(s,n):
        e={f'/art/{x}':s.ref[x]['sha256'] for x in('driver_rust.o','driver_c.o','prefix',f'{n}.C1.o')}
        return e|({f'/input/{n}.{x}.bin':INP[n][x+'_sha256'] for x in('boundary','sample')} if INP[n]['kind']=='sampled' else {})
    def make(s):
        o=s.job(dict(kind='build',c_units={n:c_unit(n) for n in F}),streams=False,art=False)
        if o.get('stopped') or not o.get('artifacts'): raise SystemExit('INCOMPLETE_TOOL: reference build failed '+json.dumps(o)[:1500])
        s.save(o); s.ref=o['artifacts']; s.build.append(dict(name='C1-C6 and harness objects',steps=o['steps'],wall=o['container_wall'],artifacts={k:v['sha256'] for k,v in s.ref.items()}))
        a=s.job(dict(kind='prefix',asks=[[n,N[n],s.streams(n)] for n in F])); s.fp_ok=[COV[n]['fingerprint']==p for n,p in zip(F,a.get('prefixes',[]))]
        if s.fp_ok!=[True]*6: raise SystemExit('INCOMPLETE_COUNT: frozen fingerprints not reproduced')
    def cell(s,e,raw,t):
        """e: roster entry. Stores the raw record beside the verdict, so the verdict can be recomputed later."""
        n=e['function']; k={x:raw[x] for x in RAW if raw.get(x)}; v=judge(n,k,e['registered'],COV[n]['fingerprint']); st=raw.get('steps',[])
        c=dict({x:e[x] for x in('stage','cell','function','profile','registered','planned','body_sha256')},**v,raw=k,replays=sum(x['kind'].startswith('replay') for x in st),compilations={x:sum(y['kind']==x for y in st) for x in('rust-candidate','harness-bridge','harness-link')},
          artifacts={x:a['sha256'] for x,a in (raw.get('artifacts') or {}).items()},started=t,ended=now(),wall=raw.get('container_wall'),steps=st,scratch_bytes=raw.get('scratch_bytes'),container_error=raw.get('container_error'))
        if v['verdict'].startswith('AGREES'): c['coverage']=coverage(n)
        s.cells.append(c); print(f"{e['stage']:9} {e['cell']:14} {e['profile']} {v['verdict']}/{v['completeness']} {v['actual']} of {e['registered']} {c['wall']}s",flush=True); s.write(); return c
    def rust(s,e,body,opened=False,swapped=False,opt=None,**kw):
        t=now(); n=e['function']
        try:
            if e['body_sha256'] and sha(body)!=e['body_sha256']: raise Refused('body differs from the roster')
            guard(body,opened)
        except Refused as x: return s.cell(e,dict(stopped='refused: '+str(x)),t)
        o=s.job(dict(kind='rust',function=n,profile=e['profile'],body=body,wrapper=wrapper(n,swapped),cap=CAP,opt=opt or {},streams=s.streams(n),expect=s.expect(n),**kw)); s.save(o,f"{e['cell']}.{e['profile']}."); return s.cell(e,o,t)
    def rerun(s,e,exe,opt):
        t=now(); n=e['function']; own=next(c for c in s.cells if f"{c['cell']}.{c['profile']}.cell"==exe)['artifacts']['cell']
        return s.cell(e,s.job(dict(kind='rerun',function=n,exe=exe,cap=CAP,opt=opt,streams=s.streams(n),expect=s.expect(n)|{'/art/'+exe:own})),t)
    def cpair(s,e):
        n,c=e['function'],e['profile']; return s.cell(e,s.job(dict(kind='c',function=n,profile=c,cap=CAP,opt={},streams=s.streams(n),expect=s.expect(n)|{f'/art/{n}.{c}.o':s.ref[f'{n}.{c}.o']['sha256']})),now())
    def bench_tree(s):
        """Clean export of the pinned commit: benchmark C files and runner only. Model translations are not in it."""
        s.bench=tempfile.mkdtemp(prefix='rlt-bench-'); g=L('frozen/dependencies.json')['repository']; q=('c11_language_features_benchmark','test_runner')
        for p in q:
            if subprocess.run(['git','-C',REPO,'rev-parse',f"{g['intake_commit']}:{p}"],capture_output=True,text=True).stdout.strip()!=g['git_objects'][p]: raise Refused('benchmark tree '+p)
        tarfile.open(fileobj=io.BytesIO(subprocess.run(['git','-C',REPO,'archive',g['intake_commit'],*q],capture_output=True,check=True).stdout)).extractall(s.bench,filter='data'); os.chmod(s.bench,0o755)
    def public(s,name,test,program,exe_timeout):
        """Unmodified public runner, one container per program. Image, exit, time and result roster are checked before anything is read from it."""
        if not hasattr(s,'bench'): s.bench_tree()
        tests=None if program is None else [test]
        if not s.ok: raise SystemExit('INCOMPLETE_SANDBOX')
        if s.left()<=0: raw=dict(image=s.image,timed_out=True)
        else:
            r=s.container(['env','PATH=/opt/shim:/usr/local/bin:/usr/bin:/bin','python3','-I','/harness/public.py'],[(s.src,'/harness'),(s.bench,'/bench')],dict(programs=None if program is None else {test:program},exe_timeout=exe_timeout),max(1,min(LIMITS['cell'],s.left())))
            try: q=json.loads(r['out'].strip().split('\n')[-1])
            except Exception: q=None
            raw=dict(image=r['image'],timed_out=r['timed_out'],oom=r['oom'],exit=r['exit'],report=q,wall=r['wall'],err=r['err'][-400:] if q is None else '')
        st=public_status(raw,tests,s.image); q=raw.get('report') if st=='COMPLETE' else None
        o=dict(name=name,status=st,program_sha256=program and sha(program),results=q['results'] if q else {},accepted=q['accepted'] if q else [],exe_timeout=exe_timeout,note=raw.get('err',''),container_wall=raw.get('wall')); s.pub.append(o)
        print(f"public    {name:28} {st} {public_outcome(o,test)[0] if test else len(o['accepted'])}",flush=True); s.write(); return o
    def results(s): return dict(stage=s.stage,run=s.k,candidate_sha256=s.cand,image=s.image,started=s.start,updated=now(),wall=round(s.spent(),1),host=dict(kernel=os.uname().release,cpu=next(l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name'))),package_sha256=s.package,build=s.build,cells=s.cells,public=s.pub,checks=s.checks)
    def write(s):
        r=s.results(); json.dump(r,open(s.d+'/results.json','w'),indent=1); json.dump(canonical(r),open(s.d+'/canonical.json','w'),indent=1,sort_keys=True)
    def seal(s,**more):
        """Close the segment: digest of every record and artifact. The candidate is checked again first."""
        if s.cand and verify_candidate()!=s.cand: raise SystemExit('REFUSED: candidate changed during the segment')
        src={f:fsha(f'{s.src}/{f}') for f in sorted(os.listdir(s.src)) if os.path.isfile(f'{s.src}/{f}')}; s.clock(0,True)
        fs=sorted(f for f in os.listdir(s.d) if os.path.isfile(f'{s.d}/{f}')); json.dump(dict(stage=s.stage,run=s.k,candidate_sha256=s.cand,image=s.image,complete=True,started=s.start,ended=now(),approvals=s.approvals,files={f:fsha(f'{s.d}/{f}') for f in fs},harness_src=src,artifacts={f:fsha(f'{s.art}/{f}') for f in sorted(os.listdir(s.art))},**more),open(s.d+'/segment.json','x'),indent=1)
# ---- stages
def pick(ro,stage): return [e for e in ro if e['stage']==stage]
def tampered(r):
    """K07: one changed byte in a subject file, a C file and an input stream. Files are read, never compiled."""
    out={}; T=tempfile.mkdtemp(prefix='rlt-k07-'); os.chmod(T,0o755)
    def flip(src,dst,at): b=bytearray(open(src,'rb').read()); b[at]^=1; os.makedirs(os.path.dirname(dst),exist_ok=True); open(dst,'wb').write(b)
    for name,u in(('subject',SUBJ['f1']['subjects'][0]),('c_file',SUBJ['f1']['c_source'])):
        read_span(REPO,u); flip(f"{REPO}/{u['path']}",f"{T}/{u['path']}",u['span'][0]+3)
        try: read_span(T,u); out[name]='ACCEPTED'
        except Refused: out[name]='REFUSED'
    os.makedirs(T+'/s'); flip(r.st+'/cb0.boundary.bin',T+'/s/cb0.boundary.bin',100); shutil.copy(r.st+'/cb0.sample.bin',T+'/s/'); os.chmod(T+'/s',0o755); real=r.st; r.st=T+'/s'
    try: o=r.job(dict(kind='rust',function='cb0',profile='R1',body=CTL['correct_references']['cb0'],wrapper=wrapper('cb0'),cap=CAP,opt={},streams=r.streams('cb0'),expect=r.expect('cb0')))
    finally: r.st=real; shutil.rmtree(T)
    out['input_stream']='REFUSED' if (o.get('stopped') or '').startswith('digest_refused') and not o['steps'] else 'ACCEPTED'; return out
def standin(name): return open(f'{H}/tests/standins/{name}.rs','rb').read()
def standin_fault(name,fn,fault): b=standin(name); a=b.index(b'fn '+fn.encode()+b'('); return splice(b,[a,b.index(b'\n',a)],fault)
def controls(r):
    ro=expected_cells('controls'); C=CTL['correct_references']; D={d['id']:d for d in CTL['disclosed_faults']}; K={k['id']:k for k in CTL['special_controls']}
    for e in pick(ro,'oracle'): r.cpair(e)
    for e in pick(ro,'K01'): r.rust(e,C[e['function']])
    for e in pick(ro,'D01-D06'): r.rust(e,D[e['cell']]['rust'])
    for k in K:
        for e in pick(ro,k): r.rust(e,K[k]['rust'],**(dict(opt=dict(limit=16),run_seconds=LIMITS['k05']) if k=='K05' else dict(swapped=k=='K08')))
    r.rerun(pick(ro,'K06')[0],'K01-cb0.R1.cell',dict(skip=1000000)); r.rerun(pick(ro,'K06b')[0],'K01-cb0.R1.cell',dict(dup=1000000))
    r.rerun(pick(ro,'NC1')[0],'D05.R1.cell',dict(swap=1000)); r.rerun(pick(ro,'NC2')[0],'D06.R1.cell',dict(swap=1000000))      # wrong bodies whose input order is also wrong
    for e in pick(ro,'NC3-NC5'): r.rust(e,nc_body(e['cell']))
    r.checks['K07_detail']=tampered(r)
    art=lambda c: next(x for x in r.cells if (x['cell'],x['profile'])==(c,'R1'))['artifacts']['cell']
    r.checks['NC6_detail']=r.job(dict(kind='ones',ones=[['D05.R1.cell',0,0],['../usr/bin/true',0,0]],expect={'/art/D05.R1.cell':art('D05')}),streams=False).get('ones')      # the second program ends with status 0 and writes no record
    o=r.job(dict(kind='ones',ones=[['D05.R1.cell',0,0]],expect={'/art/D05.R1.cell':art('D06')}),streams=False); r.checks['NC8_detail']=dict(stopped=(o.get('stopped') or '').startswith('digest_refused'),steps=len(o.get('steps') or []))
    r.public('K09',None,None,5); t='conversions/lvalue_array_fun_c4'; bad=dict(good='lvalue_array_fun_c4',failing='failing_host')
    for k,h in bad.items(): r.public(f'NC7 {k} host',t,standin(h).decode(),30); r.public(f'NC7 {k} host with D02',t,standin_fault(h,'f1',D['D02']['rust']),30)
    sys.path.insert(0,H+'/tests'); import negatives; r.checks['adjudication']=negatives.run(); r.write()
def subjects(r):
    for e in expected_cells('subjects'): r.rust(e,read_span(REPO,e['unit']).decode(),opened=True)
def blinded(r,faults):
    b={x['id']:x['rust'] for x in faults}
    for e in expected_cells('blinded',faults): r.rust(e,b[e['cell']],opened=True)
def public_stage(r,stage,faults):
    for name,t,p in public_programs(stage,faults): r.public(name,t,p,30)
def in_stream(st,n,a,b):
    if INP[n]['kind']=='exhaustive': return True
    k=struct.pack('<ii',a,b) if n=='hmix' else struct.pack('<q',a)
    for f in('boundary','sample'):
        q=open(f'{st}/{n}.{f}.bin','rb').read(); i=q.find(k)
        while i>=0:
            if i%8==0: return True
            i=q.find(k,i+1)
    return False
def witness_replays(r,items,faults,source,recorded):
    """Validity replay on the frozen R1 programs. source: directory of programs. recorded: id -> (build state, digest). Detection results are not touched."""
    fn={x['id']:x['function'] for x in faults}; ask=[]; out=[]; state={}
    for w in items:
        i=w['id']; n=fn[i]; st,dg=recorded[i]; a=witness_args(n,w); p=f'{source}/{i}.R1.cell'
        if st=='ok' and not(os.path.exists(p) and fsha(p)==dg): st='unavailable'
        state[i]=st
        if st=='ok' and a and in_domain(n,*a): shutil.copy(p,r.art); ask.append((i,a,dg))
    got={}
    for i,a,dg in ask:      # one container each, so one failure cannot touch another replay
        o=r.job(dict(kind='ones',ones=[[f'{i}.R1.cell',*a]],expect={f'/art/{i}.R1.cell':dg}),streams=False); got[i]=(o.get('ones') or [None])[0] if not o.get('sandbox_lost') and not o.get('oom') and not o.get('outer_timeout') else None
    for w in items:
        i=w['id']; n=fn[i]; a=witness_args(n,w); z=got.get(i); v,why=classify_witness(n,w,state[i],z); out.append(dict(id=i,function=n,entry=w,build=state[i],replay=z,validity=v,why=why,in_stream=in_stream(r.st,n,*a) if a and in_domain(n,*a) else None,differs_from_author=author_mismatch(w,z)))
    return out
def build_states(camp,faults):
    """R1 build of each fault, accepted only when both runs recorded the same digest."""
    A=[{c['cell']:c for c in json.load(open(seg_dir(camp,k,'blinded')+'/results.json'))['cells'] if c['profile']=='R1'} for k in(1,2)]; o={}
    for x in faults:
        a,b=(q[x['id']] for q in A); d=a['artifacts'].get('cell'); st=str(a['raw'].get('stopped') or '')
        o[x['id']]=('ok',d) if d and d==b['artifacts'].get('cell') else ('compile_failed',None) if st=='compile_failed:rust-candidate' and b['raw'].get('stopped')==st else ('unavailable',None)
    return o
# ---- commands
def segment(a):
    cand=verify_candidate(); ap=[json.load(open(f)) for f in a.approval]; require(a.stage,ap,cand); q=None
    if a.stage.startswith('blinded'):
        if not a.code_package: raise Refused('this stage needs --code-package')
        q=load_faults(a.code_package,RECEIPT[0])
    for s in STAGES[:STAGES.index(a.stage)]:
        p,_=validate_segment(a.campaign,a.run,s,cand,q,RECEIPT[0]) if s!='blinded' or q else (['needs the code package'],0)
        if p: raise Refused(f'earlier segment {s} of run {a.run} is not valid: {p[:3]}')
    d=seg_dir(a.campaign,a.run,a.stage)
    if os.path.exists(d):
        if not a.retry or any(x.startswith(a.stage+'.failed-') for x in os.listdir(os.path.dirname(d))): raise Refused('segment exists; one retry is allowed, with --retry')
        tool=not os.path.exists(d+'/segment.json') or any(c['completeness']=='INCOMPLETE_TOOL' and not c['stage'].startswith('NC') for c in json.load(open(d+'/results.json'))['cells'])
        if not tool: raise Refused('only an unfinished segment or a tool failure may be retried')
        os.rename(d,d+'.failed-1')
    u=[used_seconds(a.campaign,x) for x in('run1','run2','witness')]; left=min(LIMITS['run']-u[a.run-1],LIMITS['both']-sum(u))
    if left<=0: raise Refused('no time left in this run')
    r=Run(d,a.streams,a.stage,a.run,cand,left,u[a.run-1])
    for i,f in enumerate(a.approval): n=f'approval-{i+1}.json'; shutil.copy(f,f'{r.d}/{n}'); r.approvals.append(n)
    r.package=RECEIPT[0] if q else None; r.write(); r.verify_sandbox()
    if a.stage in('controls','subjects','blinded'): r.make()
    dict(controls=lambda: controls(r),subjects=lambda: subjects(r),blinded=lambda: blinded(r,q)).get(a.stage,lambda: public_stage(r,a.stage,q))(); r.write(); r.seal()
    p,_=validate_segment(a.campaign,a.run,a.stage,cand,q,RECEIPT[0])
    if a.stage=='controls': print(json.dumps(check_controls(r.results()),indent=1))
    print('SEGMENT','VALID' if not p else 'INVALID '+json.dumps(p,indent=1)); return bool(p)
def freeze_detection(a):
    cand=verify_candidate(); q=load_faults(a.code_package,RECEIPT[0]); P,_,t=validate_detection(a.campaign,cand,q,RECEIPT[0])
    if P: raise Refused('detection results are not complete: '+json.dumps(P[:10],indent=1))
    json.dump(detection_manifest(a.campaign,cand),open(a.campaign+'/DETECTION-FREEZE.json','x'),indent=1); print('detection freeze',fsha(a.campaign+'/DETECTION-FREEZE.json'))
def witness(a):
    """Only after both detection runs, open-input and public, are frozen and the owner has approved that exact freeze."""
    cand=verify_candidate(); z=a.campaign+'/DETECTION-FREEZE.json'
    if not os.path.exists(z): raise Refused('detection results are not frozen')
    require('witness',[json.load(open(f)) for f in a.approval],cand,fsha(z)); q=load_faults(a.code_package,RECEIPT[0]); P,_,_=validate_detection(a.campaign,cand,q,RECEIPT[0])
    if P or json.load(open(z))!=detection_manifest(a.campaign,cand): raise Refused('detection results are incomplete or changed after the freeze: '+json.dumps(P[:5]))
    if fsha(a.witness_package)!=RECEIPT[2]: raise Refused('witness package digest differs from the committed receipt')
    with tarfile.open(a.witness_package) as t:
        m=[x for x in t if os.path.basename(x.name)=='faults-witnesses.json']
        if len(m)!=1 or not m[0].isfile(): raise Refused('witness package structure')
        items=load_witnesses(t.extractfile(m[0]).read(),[x['id'] for x in q])
    left=LIMITS['both']-sum(used_seconds(a.campaign,x) for x in('run1','run2','witness')); r=Run(a.campaign+'/witness',a.streams,'witness',0,cand,left)
    for i,f in enumerate(a.approval): n=f'approval-{i+1}.json'; shutil.copy(f,f'{r.d}/{n}'); r.approvals.append(n)
    r.verify_sandbox(); o=witness_replays(r,items,q,seg_dir(a.campaign,1,'blinded')+'/artifacts',build_states(a.campaign,q))
    json.dump(dict(stage='witness',detection_freeze_sha256=fsha(z),witness_package_sha256=RECEIPT[2],witness=o),open(r.d+'/results.json','w'),indent=1); r.seal()
def main():
    p=argparse.ArgumentParser(); q=p.add_subparsers(dest='cmd',required=True); c=q.add_parser('calibrate'); c.add_argument('run_dir'); c.add_argument('--streams',required=True)
    s=q.add_parser('segment'); s.add_argument('stage',choices=STAGES); s.add_argument('--run',type=int,choices=(1,2),required=True); s.add_argument('--retry',action='store_true'); f=q.add_parser('freeze-detection'); w=q.add_parser('witness'); w.add_argument('--witness-package',required=True)
    for x in(s,f,w): x.add_argument('--campaign',required=True); x.add_argument('--code-package',required=x is not s)
    for x in(s,w): x.add_argument('--streams',required=True); x.add_argument('--approval',action='append',default=[])
    a=p.parse_args()
    if hasattr(a,'campaign'): a.campaign=os.path.abspath(a.campaign)
    try:
        if a.cmd=='calibrate':
            r=Run(a.run_dir,a.streams,'calibrate'); r.verify_sandbox(); r.make()
            for e in pick(expected_cells('controls'),'K01'): r.rust(e,CTL['correct_references'][e['function']])
            r.write(); r.clock(0,True)
        else: sys.exit(dict(segment=segment,witness=witness).get(a.cmd,freeze_detection)(a) or 0)
    except Refused as e: raise SystemExit('REFUSED: '+str(e))
if __name__=='__main__': main()
