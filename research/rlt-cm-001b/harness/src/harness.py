"""RLT-CM-001B harness. usage: python3 -I src/harness.py STAGE RUN_DIR [--streams DIR] [--approval FILE] [...]
Open stages: calibrate (K01 only), controls (all disclosed controls that use no model-generated file).
Closed stages, each refused without its own owner approval: subjects, disclosed-public, blinded, blinded-public, witness."""
import argparse,base64,datetime,json,os,shutil,subprocess,sys,tarfile,tempfile,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import sandbox as S; from core import *
from report import public_detects
now=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
class Run:
    def __init__(s,d,streams):
        s.d=os.path.abspath(d); s.st=os.path.abspath(streams); s.art=s.d+'/artifacts'; os.makedirs(s.art,exist_ok=False); os.chmod(s.art,0o755); s.cells=[]; s.t0=time.time(); s.ok=False; s.start=now()
        s.src=s.d+'/harness-src'; shutil.copytree(H+'/src',s.src,ignore=shutil.ignore_patterns('__pycache__')); os.chmod(s.d,0o755)
    def verify_sandbox(s):
        p=s.d+'/sandbox.json'; r=subprocess.run([sys.executable,'-I',H+'/probes/verify_sandbox.py',p]); q=json.load(open(p)) if os.path.exists(p) else {}
        s.ok=r.returncode==0 and q.get('all_passed') and q.get('image')==S.pins()['image']['digest'] and q.get('flags')==S.flags() and q.get('boot_id')==open('/proc/sys/kernel/random/boot_id').read().strip()
        if not s.ok: raise SystemExit('INCOMPLETE_SANDBOX: no candidate was opened')
    def job(s,j,streams=True,art=True,extra=()):
        """Start one sandboxed job. The inner limit is the registered one; the outer limit only catches a stuck container."""
        if not s.ok: return dict(sandbox_lost='sandbox not verified in this run')
        left=LIMITS['run']-(time.time()-s.t0)
        if left<=0: return dict(stopped='run timeout')
        cell=min(j.get('cell_seconds',LIMITS['cell']),left); j=dict(j,cell_seconds=cell,compile_seconds=LIMITS['compile'])
        m=[(s.src,'/harness'),*([(s.st,'/input')] if streams else []),*([(s.art,'/art')] if art else []),*extra]
        r=S.run(['python3','-I','/harness/incell.py'],mounts=m,stdin=json.dumps(j).encode(),timeout=cell+90)
        try: o=json.loads(r['out'].strip().split('\n')[-1])
        except Exception: o=dict(steps=[],artifacts={},stopped='',container_error=r['err'][-500:])
        o.update(outer_timeout=r['timed_out'],oom=r['oom'],container_wall=r['wall'],container_exit=r['exit'])
        if r['image']!=S.pins()['image']['digest']: o=dict(sandbox_lost='image digest changed')
        return o
    def save(s,o,prefix=''):
        for n,a in (o.get('artifacts') or {}).items():
            b=base64.b64decode(a.pop('b64')); assert sha(b)==a['sha256']; q=f'{s.art}/{prefix}{n}'; open(q,'wb').write(b); os.chmod(q,0o755)
    def streams(s,n): return [f'/input/{n}.boundary.bin',f'/input/{n}.sample.bin'] if INP[n]['kind']=='sampled' else []
    def expect(s,n):
        e={f'/art/{x}':s.build['artifacts'][x]['sha256'] for x in('driver_rust.o','driver_c.o','prefix',f'{n}.C1.o')}
        if INP[n]['kind']=='sampled': e|={f'/input/{n}.boundary.bin':INP[n]['boundary_sha256'],f'/input/{n}.sample.bin':INP[n]['sample_sha256']}
        return e
    def make(s):
        o=s.job(dict(kind='build',c_units={n:c_unit(n) for n in F}),streams=False,art=False)
        if o.get('stopped') or not o.get('artifacts'): raise SystemExit('INCOMPLETE_TOOL: reference build failed '+json.dumps(o)[:1500])
        s.save(o); s.build=o; s.log('build','C1-C6 builds and harness objects',o)
        a=s.job(dict(kind='prefix',asks=[[n,N[n],s.streams(n)] for n in F])); s.fp_ok=[COV[n]['fingerprint']==p for n,p in zip(F,a.get('prefixes',[]))]
        if s.fp_ok!=[True]*6: raise SystemExit('INCOMPLETE_COUNT: frozen fingerprints not reproduced')
    def log(s,stage,name,o): s.other=getattr(s,'other',[])+[dict(stage=stage,name=name,steps=o.get('steps'),wall=o.get('container_wall'),scratch_bytes=o.get('scratch_bytes'),artifacts={k:v['sha256'] for k,v in (o.get('artifacts') or {}).items()})]
    def cell(s,stage,cid,n,profile,raw,planned,want=None,t=None,ledger=None,**more):
        want=want or COV[n]['fingerprint']; r=raw.get('run'); pre=None
        if r and r.get('capped'): pre=raw.get('prefix')==r['fingerprint'] and r['count']==raw['prefix']['count']
        v=judge(n,raw,planned,want,pre); steps=raw.get('steps',[])
        c=dict(stage=stage,cell=cid,function=n,profile=profile,planned=planned if ledger is None else ledger,**v,divergent=r and r['divergent'],panics=r and r['panics'],fingerprint=r and r['fingerprint'],first=(r or {}).get('first',[])[:3],replay=raw.get('replay'),
          replays=sum(x['kind'].startswith('replay') for x in steps),compilations={k:sum(x['kind']==k for x in steps) for k in('rust-candidate','harness-bridge','harness-link')},
          artifacts={k:a['sha256'] for k,a in (raw.get('artifacts') or {}).items()},started=t,ended=now(),wall=raw.get('container_wall'),steps=steps,scratch_bytes=raw.get('scratch_bytes'),oom=raw.get('oom'),stopped=raw.get('stopped'),container_error=raw.get('container_error'),**more)
        if v['verdict'].startswith('AGREES'): c['coverage']=coverage(n)
        s.cells.append(c); print(f"{stage:9} {cid:14} {profile} {v['verdict']}/{v['completeness']} {v['actual']} of {planned} {c['wall']}s",flush=True); s.write(); return c
    def rust(s,stage,cid,n,profile,body,opened=False,swapped=False,planned=None,opt=None,**kw):
        t=now(); planned=planned or N[n]
        try: guard(body,opened)
        except Refused as e: return s.cell(stage,cid,n,profile,dict(stopped='refused: '+str(e)),planned,t=t)
        j=dict(kind='rust',function=n,profile=profile,body=body,wrapper=wrapper(n,swapped),cap=CAP,opt=opt or {},streams=s.streams(n),expect=s.expect(n),**kw); o=s.job(j)
        if o.get('stopped','') and o['stopped'].startswith('compile_failed') and not opened: print(o['steps'][-1].get('stderr','')[:600])
        s.save(o,f'{cid}.{profile}.'); return s.cell(stage,cid,n,profile,o,planned,t=t,body_sha256=sha(body))
    def rerun(s,stage,cid,n,profile,exe,opt,planned,ledger=None):
        t=now(); a=fsha(f'{s.art}/{exe}'); return s.cell(stage,cid,n,profile,s.job(dict(kind='rerun',function=n,exe=exe,cap=CAP,opt=opt,streams=s.streams(n),expect=s.expect(n)|{'/art/'+exe:a})),planned,t=t,ledger=ledger,reused=a)
    def public(s,name,programs,exe_timeout):
        """Unmodified public runner on a clean export of the pinned commit: benchmark C files and runner only."""
        if not hasattr(s,'bench'):
            s.bench=tempfile.mkdtemp(prefix='rlt-bench-'); g=L('frozen/dependencies.json')['repository']
            for p in('c11_language_features_benchmark','test_runner'):
                got=subprocess.run(['git','-C',REPO,'rev-parse',f"{g['intake_commit']}:{p}"],capture_output=True,text=True).stdout.strip()
                if got!=g['git_objects'][p]: raise Refused('benchmark tree '+p)
            tarfile.open(fileobj=__import__('io').BytesIO(subprocess.run(['git','-C',REPO,'archive',g['intake_commit'],'c11_language_features_benchmark','test_runner'],capture_output=True,check=True).stdout)).extractall(s.bench,filter='data'); os.chmod(s.bench,0o755)
        if not s.ok: raise SystemExit('INCOMPLETE_SANDBOX')
        r=S.run(['env','PATH=/opt/shim:/usr/local/bin:/usr/bin:/bin','python3','-I','/harness/public.py'],mounts=[(s.src,'/harness'),(s.bench,'/bench')],stdin=json.dumps(dict(programs=programs,exe_timeout=exe_timeout)).encode(),timeout=LIMITS['cell'])
        try: o=json.loads(r['out'].strip().split('\n')[-1])
        except Exception: o=dict(failed=True,err=r['err'][-1500:],timed_out=r['timed_out'],oom=r['oom'])
        o.update(name=name,container_wall=r['wall'],exe_timeout=exe_timeout); s.pub=getattr(s,'pub',[])+[o]; s.write(); return o
    def summary(s):
        """C4: planned minus actual, per stage, each difference tied to named cells."""
        z={}
        for c in s.cells:
            q=z.setdefault(c['stage'],dict(cells=0,planned=0,actual=0,replays=0,rust_compilations=0,harness_builds=0,wall=0,shortfalls=[],unexplained=0)); q['cells']+=1; q['planned']+=c['planned']; q['actual']+=c['actual']; q['replays']+=c['replays']; q['rust_compilations']+=c['compilations']['rust-candidate']; q['harness_builds']+=c['compilations']['harness-bridge']+c['compilations']['harness-link']; q['wall']=round(q['wall']+(c['wall'] or 0),1)
            d=c['planned']-c['actual']
            if d: q['shortfalls'].append([c['cell'],c['profile'],c['completeness'],d]); q['unexplained']+=d if c['completeness'] in('COMPLETE',) else 0
        return z
    def canonical(s):
        keep=('stage','cell','function','profile','planned','actual','verdict','completeness','reason','divergent','panics','fingerprint','first','replay','replays','artifacts','body_sha256','by_panic')
        return dict(image=S.pins()['image']['digest'],build=[{k:x[k] for k in('stage','name','artifacts')} for x in getattr(s,'other',[])],cells=[{k:c.get(k) for k in keep} for c in s.cells],public=[{k:v for k,v in p.items() if 'wall' not in k} for p in getattr(s,'pub',[])],checks=getattr(s,'checks',{}))
    def write(s):
        json.dump(dict(started=s.start,updated=now(),wall=round(time.time()-s.t0,1),host=dict(kernel=os.uname().release,cpu=next(l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name'))),build=getattr(s,'other',[]),cells=s.cells,public=getattr(s,'pub',[]),checks=getattr(s,'checks',{}),ledger=s.summary()),open(s.d+'/results.json','w'),indent=1)
        json.dump(s.canonical(),open(s.d+'/canonical.json','w'),indent=1,sort_keys=True)
def k01(r,stage='K01'):
    for n in F:
        for p in('R1','R2'): r.rust(stage,'K01-'+n,n,p,CTL['correct_references'][n])
def tampered(r):
    """K07: one changed byte in a subject file, a C file and an input stream. Files are read, never compiled."""
    out={}; T=tempfile.mkdtemp(prefix='rlt-k07-'); os.chmod(T,0o755)
    def flip(src,dst,at): b=bytearray(open(src,'rb').read()); b[at]^=1; os.makedirs(os.path.dirname(dst),exist_ok=True); open(dst,'wb').write(b)
    for name,u in(('subject',SUBJ['f1']['subjects'][0]),('c_file',SUBJ['f1']['c_source'])):
        read_span(REPO,u); flip(f"{REPO}/{u['path']}",f"{T}/{u['path']}",u['span'][0]+3)
        try: read_span(T,u); out[name]='ACCEPTED'
        except Refused as e: out[name]='REFUSED'
    os.makedirs(T+'/s'); flip(r.st+'/cb0.boundary.bin',T+'/s/cb0.boundary.bin',100); shutil.copy(r.st+'/cb0.sample.bin',T+'/s/'); os.chmod(T+'/s',0o755)
    real=r.st; r.st=T+'/s'
    try: o=r.job(dict(kind='rust',function='cb0',profile='R1',body=CTL['correct_references']['cb0'],wrapper=wrapper('cb0'),cap=CAP,opt={},streams=r.streams('cb0'),expect=r.expect('cb0')))
    finally: r.st=real; shutil.rmtree(T)
    out['input_stream']='REFUSED' if (o.get('stopped') or '').startswith('digest_refused') and not o['steps'] else 'ACCEPTED'; return out
def controls(r):
    X=r.checks={}
    for n in F:                                                                   # oracle consistency, C2-C6 against C1
        for c in('C2','C3','C4','C5','C6'):
            t=now(); o=r.job(dict(kind='c',function=n,profile=c,cap=CAP,opt={},streams=r.streams(n),expect=r.expect(n)|{f'/art/{n}.{c}.o':r.build['artifacts'][f'{n}.{c}.o']['sha256']}))
            z=r.cell('oracle',f'{n}',n,c,o,N[n],t=t); z['silent']=bool(o.get('run')) and o['run']['stderr_bytes']==0 and o['run']['exit']==0
    X['oracle']=all(c['completeness']=='COMPLETE' and c['verdict'].startswith('AGREES') and c['silent'] for c in r.cells if c['stage']=='oracle')
    k01(r); V=lambda cid: {c['profile']:c for c in r.cells if c['cell']==cid}
    X['K01']=all(c['verdict']==('AGREES_EXHAUSTIVE' if INP[c['function']]['kind']=='exhaustive' else 'AGREES_ON_SAMPLE') for c in r.cells if c['stage']=='K01')
    for d in CTL['disclosed_faults']:
        for p in('R1','R2'): r.rust('D01-D06',d['id'],d['function'],p,d['rust'])
        X[d['id']]=all(c['verdict']=='DIVERGES' for c in V(d['id']).values())
    for k in CTL['special_controls']:
        for p in('R1','R2'):
            if k['id']=='K05': r.rust('K05','K05','choose',p,k['rust'],planned=16,opt=dict(limit=16),run_seconds=LIMITS['k05'])
            else: r.rust(k['id'],k['id'],k['function'],p,k['rust'],swapped=k['id']=='K08')
        v=V(k['id']); got={p:v[p]['verdict']+('/'+v[p]['completeness'] if v[p]['verdict']=='INCONCLUSIVE' else ' (panic)' if '(panic)' in k['expected'][p] and v[p].get('by_panic') else '') for p in v}; X[k['id']]=got==k['expected']
    e='K01-cb0.R1.cell'; a=r.rerun('K06','K06','cb0','R1',e,dict(skip=1000000),N['cb0'],ledger=N['cb0']-1); X['K06']=(a['verdict'],a['completeness'],a['actual'])==('INCONCLUSIVE','INCOMPLETE_COUNT',N['cb0']-1)
    b=r.rerun('K06b','K06b','cb0','R1',e,dict(dup=1000000),N['cb0']); X['K06b']=(b['verdict'],b['completeness'],b['actual'],b['reason'])==('INCONCLUSIVE','INCOMPLETE_COUNT',N['cb0'],'fingerprint differs')
    X['K07_detail']=tampered(r); X['K07']=set(X['K07_detail'].values())=={'REFUSED'}
    q=r.public('K09 empty program',None,5); was=next(z for z in json.load(open(B+'/../rlt-cm-001a/evidence/harness_probe.json')) if z['label']=='clang_empty'); X['K09']=q.get('total')==131 and len(q['accepted'])==114 and sorted(set(q['results'])-set(q['accepted']))==sorted(was['failed'])
    X['ledger_explained']=all(z['unexplained']==0 for z in r.summary().values()); X['all']=all(v for k,v in X.items() if k!='K07_detail'); r.write(); print(json.dumps(X,indent=1))
# ---- closed stages. Written and tested on hand-written stand-ins; refused here until the owner approves.
def subjects(r,spec,root,opened):
    for n,v in spec.items():
        for c in v['classes']:
            u=next(z for z in v['subjects'] if z['path']==c['representative'] and z['class_id']==c['id']); body=read_span(root,u).decode()
            for p in('R1','R2'): r.rust('subjects',c['id'],n,p,body,opened=opened)
def blinded(r,faults,opened):
    for x in faults:
        for p in('R1','R2'): r.rust('blinded',x['id'],x['function'],p,x['rust'],opened=opened)
def hosts(spec,root):
    h={}
    for n,v in spec.items(): u=next(z for z in v['subjects'] if z['path']==v['host_for_faults']); read_span(root,u); h[n]=(v['test'],open(os.path.join(root,u['path']),'rb').read(),u['span'])
    return h
def faults_public(r,label,faults,host):
    for x in faults: t,b,sp=host[x['function']]; r.public(f"{label} {x['id']}",{t:splice(b,sp,x['rust'])},30)
def witness(r,items,faults):
    """Validity replay on the stored R1 builds. It never changes a detection result."""
    fn={x['id']:x['function'] for x in faults}; out=[]; todo=[w for w in items if os.path.exists(f"{r.art}/{w['id']}.R1.cell")]
    o=r.job(dict(kind='ones',ones=[[w['id']+'.R1.cell',w['witness'][0],(w['witness']+[0])[1]] for w in todo],expect={}),streams=False); got={w['id']:z for w,z in zip(todo,o.get('ones',[]))}
    for w in items:
        n=fn[w['id']]; a,b=(w['witness']+[0])[:2]; z=got.get(w['id']); d=in_domain(n,a,b); out.append(dict(id=w['id'],function=n,in_domain=d,compiled=z is not None,differs=bool(z and z['finished'] and z['differs']),c_matches_model=bool(d and z and z['c_value']==cval(n,a,b)),in_stream=in_stream(r.st,n,a,b) if d else None))
        out[-1]['valid']=out[-1]['in_domain'] and out[-1]['compiled'] and out[-1]['differs'] and out[-1]['c_matches_model']
    return out
def in_stream(st,n,a,b):
    if INP[n]['kind']=='exhaustive': return True
    import struct; k=struct.pack('<ii',a,b) if n=='hmix' else struct.pack('<q',a)
    for f in('boundary','sample'):
        q=open(f'{st}/{n}.{f}.bin','rb').read(); i=q.find(k)
        while i>=0:
            if i%8==0: return True
            i=q.find(k,i+1)
    return False
def main():
    p=argparse.ArgumentParser(); p.add_argument('stage',choices=['calibrate','controls',*STAGE_NEEDS]); p.add_argument('run_dir'); p.add_argument('--streams',required=True); p.add_argument('--approval'); p.add_argument('--package'); p.add_argument('--code-package'); p.add_argument('--detection',nargs=2); a=p.parse_args()
    if a.stage in STAGE_NEEDS:
        try: require(a.stage,a.approval)
        except Refused as e: raise SystemExit('REFUSED: '+str(e))
    r=Run(a.run_dir,a.streams); r.verify_sandbox(); r.make()
    if a.stage=='calibrate': k01(r); r.write()
    elif a.stage=='controls': controls(r)
    else:
        rc=re.findall(r'`([0-9a-f]{64})`',open(B+'/reviews/G2-SEALED-PACKAGE-RECEIPT.md').read())
        if a.stage=='subjects': subjects(r,SUBJ,REPO,True)
        elif a.stage=='disclosed-public': faults_public(r,'disclosed',CTL['disclosed_faults'],hosts(SUBJ,REPO))
        elif a.stage in('blinded','blinded-public'):
            q=load_faults(a.package,rc[0]); blinded(r,q,True) if a.stage=='blinded' else faults_public(r,'blinded',q,hosts(SUBJ,REPO))
        else:                                                                     # witness: only after both detection runs are frozen
            ap=json.load(open(a.approval)); fz=ap.get('detection_results_sha256') or []
            if len(a.detection or [])!=2 or [fsha(x+'/canonical.json') for x in a.detection]!=fz: raise SystemExit('REFUSED: both frozen detection results must match the digests in the approval')
            if fsha(a.package)!=rc[2]: raise SystemExit('REFUSED: witness package digest differs from the committed receipt')
            q=load_faults(a.code_package,rc[0])
            for x in q:
                e=f"{x['id']}.R1.cell"
                if os.path.exists(f'{a.detection[0]}/artifacts/{e}'): shutil.copy(f'{a.detection[0]}/artifacts/{e}',r.art)
            with tarfile.open(a.package) as t: w=json.load(t.extractfile(next(m for m in t if os.path.basename(m.name)=='faults-witnesses.json')))
            w=w if isinstance(w,list) else w.get('witnesses',w.get('faults')); r.checks=dict(witness=witness(r,w,q))
        r.write()
if __name__=='__main__': main()
