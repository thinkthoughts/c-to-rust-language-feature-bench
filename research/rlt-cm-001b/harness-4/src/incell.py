"""Runs inside the sandbox. Reads one job (JSON) on stdin, prints one JSON result. Compiles, runs, replays; decides nothing."""
import base64,hashlib,json,os,signal,struct,subprocess,sys,time
W='/scratch'; J=json.load(sys.stdin); T0=time.time(); out=dict(steps=[],artifacts={})
sha=lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest()
def do(kind,cmd,timeout,errfile=None):
    """One child process: wall time, CPU time, peak memory, exit status."""
    e=open(errfile or W+'/err','wb'); t=time.time(); p=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=e,stdin=subprocess.DEVNULL,start_new_session=True); to=False
    while True:
        pid,st,ru=os.wait4(p.pid,os.WNOHANG)
        if pid: break
        if time.time()-t>timeout and not to: to=True; os.killpg(p.pid,signal.SIGKILL)
        time.sleep(.002 if time.time()-t<1 else .05)
    p.returncode=0; e.close(); x=os.waitstatus_to_exitcode(st)
    s=dict(kind=kind,exit=x,timed_out=to,wall=round(time.time()-t,3),cpu=round(ru.ru_utime+ru.ru_stime,3),peak_kib=ru.ru_maxrss,stderr_bytes=os.path.getsize(errfile or W+'/err'))
    if x!=0 or (kind.startswith('run-c') and s['stderr_bytes']): s['stderr']=open(errfile or W+'/err','rb').read()[:1500].decode('utf-8','replace')
    out['steps'].append(s); return s
def stop(why): out['stopped']=why; raise SystemExit
def comp(kind,cmd):
    s=do(kind,cmd,J['compile_seconds'])
    if s['timed_out']: stop('compile_timeout')
    if s['exit']!=0: stop('compile_failed:'+kind)
def keep(*n):
    for f in n: out['artifacts'][f]=dict(sha256=sha(f'{W}/{f}'),b64=base64.b64encode(open(f'{W}/{f}','rb').read()).decode())
def put(n,t): open(f'{W}/{n}','w').write(t)
def record(p,nonce):
    """Read a progress record. fresh is true only when this very start wrote it."""
    if not os.path.exists(p) or os.path.getsize(p)<96: return None
    b=open(p,'rb').read(); h=struct.unpack_from('<12Q',b); d=[struct.unpack_from('<Q4qQ',b,96+48*i) for i in range(16)]; hx=lambda c,q: dict(count=c,sum='%016x'%q[0],xor='%016x'%q[1],chain='%016x'%q[2])
    return dict(fresh=h[8]==nonce,count=h[0],finished=bool(h[1]),capped=bool(h[2]),divergent=h[3],panics=h[4],fingerprint=hx(h[0],h[5:8]) if h[1] else None,first_fingerprint=hx(d[0][0]+1,h[9:12]) if h[3] else None,
      first=[dict(index=q[0],a=q[1],b=q[2],c_value=q[3],rust_value=None if q[5] else q[4],panic=bool(q[5])) for q in d[:min(16,h[3])]],raw0=d[0])
def fresh(p):
    if os.path.lexists(p): os.unlink(p)
    return int.from_bytes(os.urandom(7),'little')+1
def one(a,b,exe,tag):
    k=fresh(W+'/one'); s=do('replay-'+tag,[exe,W+'/one',str(k),'one',str(a),str(b)],J.get('replay_seconds',60)); r=record(W+'/one',k); z=r and r['raw0']
    return dict(exit=s['exit'],timed_out=s['timed_out'],recorded=r is not None,fresh=bool(r and r['fresh']),finished=bool(r and r['finished']),count=r['count'] if r else 0,a=z and z[1],b=z and z[2],c_value=z and z[3],rust_value=None if not z or z[5] else z[4],panic=bool(z and z[5]),differs=bool(r and r['divergent']))
def prefix(n):
    s=do('prefix',['sh','-c','"$0" "$@" > '+W+'/prefix.json','/art/prefix',J['function'],str(n),*J['streams']],600)
    return json.load(open(W+'/prefix.json')) if s['exit']==0 and not s['timed_out'] else None
def digests():
    for p,d in J.get('expect',{}).items():
        if sha(p)!=d: stop('digest_refused:'+p)
def execute(exe,tag):
    o=J['opt']; left=J['cell_seconds']-(time.time()-T0); k=fresh(W+'/rec')
    s=do('run-'+tag,[exe,W+'/rec',str(k),'full',J['function'],str(J['cap']),*[str(o.get(k,-1)) for k in('skip','dup','swap','limit')],*J['streams']],max(1,min(left,J.get('run_seconds',left))),W+'/run.err')
    r=record(W+'/rec',k)
    if r: r.pop('raw0'); r['first']=r['first'][:3]
    out['run']=dict(r or dict(fresh=False,count=0,finished=False,capped=False,divergent=0,panics=0,fingerprint=None,first_fingerprint=None,first=[]),exit=s['exit'],timed_out=s['timed_out'],stderr_bytes=s['stderr_bytes'])
    if r and r['divergent']: f=r['first'][0]; out['replay']=one(f['a'],f['b'],exe,tag); out['prefix_first']=prefix(f['index']+1)
    if r and r['finished'] and r['capped']: out['prefix']=prefix(r['count'])
CC={'C1':['clang','-std=c11','-O0'],'C2':['clang','-std=c11','-O2'],'C3':['gcc-13','-std=c11','-O0'],'C4':['gcc-13','-std=c11','-O2'],
    'C5':['clang','-std=c11','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all'],'C6':['gcc-13','-std=c11','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all']}
RS={'R1':['rustc','-F','unsafe_code'],'R2':['rustc','-F','unsafe_code','-O']}
try:
    digests(); k=J['kind']
    if k=='build':          # harness objects and every C build of every function
        comp('harness-c',['clang','-O2','-c','/harness/driver.c','-o',W+'/driver_rust.o']); comp('harness-c',['clang','-O2','-DCAND_C','-c','/harness/driver.c','-o',W+'/driver_c.o']); comp('harness-c',['clang','-O2','/harness/prefix.c','-o',W+'/prefix']); keep('driver_rust.o','driver_c.o','prefix')
        for f,t in J['c_units'].items():
            put(f+'.c',t)
            for c,cmd in CC.items():
                n=f'{f}.{c}.o'; comp('c-reference',[*cmd,'-DWRAP='+('ref_call' if c=='C1' else 'cand_call'),'-c',f'{W}/{f}.c','-o',f'{W}/{n}'])
                comp('harness-objcopy',['objcopy','--keep-global-symbol='+('ref_call' if c=='C1' else 'cand_call'),f'{W}/{n}']); keep(n)   # f1 is not static in C: two builds must not share the symbol
    elif k=='c':
        c=J['profile']; comp('harness-link',[*CC[c][:1],*[x for x in CC[c] if 'sanitize=' in x],'/art/driver_c.o',f'/art/{J["function"]}.C1.o',f'/art/{J["function"]}.{c}.o','-o',W+'/cell']); execute(W+'/cell','c-pair')
    elif k=='rust':
        put('subject.rs',J['body']+'\n'+J['wrapper']+'\n'); comp('rust-candidate',[*RS[J['profile']],'--crate-type','rlib','--crate-name','subject','-o',W+'/libsubject.rlib',W+'/subject.rs'])
        comp('harness-bridge',['rustc','-O','--crate-type','staticlib','--crate-name','bridge','--extern',f'subject={W}/libsubject.rlib','-o',W+'/libbridge.a','/harness/bridge.rs'])
        comp('harness-link',['clang','/art/driver_rust.o',f'/art/{J["function"]}.C1.o',W+'/libbridge.a','-lpthread','-ldl','-lm','-s','-o',W+'/cell']); keep('cell'); execute(W+'/cell','rust')
    elif k=='rerun': execute('/art/'+J['exe'],'rust')
    elif k=='ones': out['ones']=[one(a,b,'/art/'+e,'rust') for e,a,b in J['ones']]
    elif k=='prefix':
        for f,n,st in J['asks']: do('prefix',['sh','-c','"$0" "$@" > '+W+'/prefix.json','/art/prefix',f,str(n),*st],600); out.setdefault('prefixes',[]).append(json.load(open(W+'/prefix.json')))
    elif k=='shell': s=do('version',['sh','-c',J['script']+' > '+W+'/o 2>&1'],60); out['text']=open(W+'/o').read()
except SystemExit: pass
except MemoryError: out['stopped']='memory'
except OSError as e: out['stopped']=('resource:' if e.errno in(28,12,11) else 'tool:')+str(e)
v=os.statvfs(W); out['scratch_bytes']=(v.f_blocks-v.f_bfree)*v.f_frsize; out['wall']=round(time.time()-T0,3); print(json.dumps(out))
