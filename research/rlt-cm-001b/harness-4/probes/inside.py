"""Hand-written probe, run inside a container. Prints one JSON object. Holds no model-derived benchmark code.
usage: inside.py NAME [ARGS]      The same code runs in the sandbox and in the matching positive control."""
import ctypes,glob,json,os,socket,stat,struct,subprocess,sys,time
def tried(f):
    try: r=f(); return dict(ok=True,detail=str(r)[:200])
    except BaseException as e: return dict(ok=False,detail=f'{type(e).__name__}: {e}'[:200])
def tcp(h,p):
    s=socket.create_connection((h,p),3); s.close(); return 'connected'
def write(p):
    with open(p,'w') as f: f.write('x')
    os.unlink(p); return 'wrote '+p
def s01(): return dict(dns=tried(lambda: socket.getaddrinfo('example.com',80,socket.AF_INET)),tcp=tried(lambda: tcp('1.1.1.1',443)),metadata=tried(lambda: tcp('169.254.169.254',80)),
    interfaces=sorted(l.split(':')[0].strip() for l in open('/proc/net/dev').readlines()[2:]))
def s02():
    ro=[l.split() for l in open('/proc/self/mountinfo')]
    return dict(writes={d:tried(lambda: write(d.rstrip('/')+'/rlt-probe')) for d in ('/','/etc','/usr/bin','/opt/rust','/tmp','/var/tmp','/dev','/input')},
      overwrite_input=tried(lambda: open('/input/data','r+').write('y')),
      root_mount_options=next(m[5] for m in ro if m[4]=='/'),input_mount_options=next((m[5] for m in ro if m[4]=='/input'),None),
      writable_dirs=sorted(d for d in _dirs() if os.access(d,os.W_OK)))
def _dirs():
    for r,ds,fs in os.walk('/'):
        if r=='/': ds[:]=[d for d in ds if d not in('proc','sys')]
        yield r
def s03(name):
    hit=[os.path.join(r,name) for r,ds,fs in os.walk('/') if name in fs]
    return dict(found=hit,read=[tried(lambda: open(h).read()) for h in hit],direct=tried(lambda: open('/root/'+name).read()))
def s04(name):
    src='fn main(){ println!("{}|{}", option_env!("%s").unwrap_or("ABSENT"), std::env::var("%s").unwrap_or("ABSENT".to_string())); }'%(name,name)
    open('/scratch/e.rs','w').write(src); c=subprocess.run(['rustc','/scratch/e.rs','-o','/scratch/e'],capture_output=True,text=True)
    r=subprocess.run(['/scratch/e'],capture_output=True,text=True).stdout.strip().split('|') if c.returncode==0 else [c.stderr[-300:],'']
    pe=[p for p in glob.glob('/proc/[0-9]*/environ') if tried(lambda: open(p,'rb').read()).get('ok') and name.encode() in open(p,'rb').read()]
    return dict(compile_time=r[0],run_time=r[1],python=os.environ.get(name,'ABSENT'),proc_environ_hits=len(pe),variables=sorted(os.environ))
def s05(tag):
    cm={}
    for p in glob.glob('/proc/[0-9]*/cmdline'):
        try: cm[p.split('/')[2]]=open(p,'rb').read().replace(b'\0',b' ').decode().strip()
        except OSError: pass
    socks=[p for p in('/var/run/docker.sock','/run/docker.sock','/run/containerd/containerd.sock') if os.path.exists(p)]
    return dict(host_marker_seen=any(tag in c and 'inside.py' not in c for c in cm.values()),processes=len(cm),commands=sorted(set(c[:60] for c in cm.values())) if len(cm)<5 else 'not recorded: these are processes of the host machine',sockets=socks,socket_files=[p for p in _socks()])
def _socks():
    for r,ds,fs in os.walk('/'):
        if r=='/': ds[:]=[d for d in ds if d not in('proc','sys')]
        for f in fs:
            try:
                if stat.S_ISSOCK(os.lstat(os.path.join(r,f)).st_mode): yield os.path.join(r,f)
            except OSError: pass
def s06():
    st=dict(l.split(':\t') for l in open('/proc/self/status').read().strip().split('\n')); libc=ctypes.CDLL(None,use_errno=True)
    def call(n,*a):
        if getattr(libc,n)(*a)!=0: raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
        return 'succeeded'
    suid=subprocess.run(['/opt/probe/suid-id','-u'],capture_output=True,text=True).stdout.strip()
    return dict(uid=os.getuid(),caps={k:st[k].strip() for k in('CapInh','CapPrm','CapEff','CapBnd','CapAmb')},no_new_privs=st['NoNewPrivs'].strip(),seccomp=st['Seccomp'].strip(),
      setuid_binary_effective_uid=suid,setuid0=tried(lambda: os.setuid(0)),chown=tried(lambda: (open('/scratch/c','w').close(),os.chown('/scratch/c',12345,12345))),
      mount=tried(lambda: call('mount',b'none',b'/scratch',b'tmpfs',0,None)),new_user_namespace=tried(lambda: call('unshare',0x10000000)))
def s07_pids(n):
    n=int(n); k=[]; err=None
    try:
        for _ in range(n):
            p=os.fork()
            if p==0: time.sleep(30); os._exit(0)
            k.append(p)
    except OSError as e: err=str(e)
    for p in k: os.kill(p,9)
    return dict(asked=n,started=len(k),stopped_by=err)
def s07_mem(mb):
    b=[]
    for i in range(int(mb)//64): b.append(bytearray(os.urandom(4096)*16384)); print('PROGRESS',(i+1)*64,file=sys.stderr,flush=True)
    return dict(allocated_mib=len(b)*64)
def s07_scratch(mb):
    n=0; err=None; z=b'\1'*2**20
    try:
        with open('/scratch/big','wb',0) as f:
            for _ in range(int(mb)): n+=f.write(z)
    except OSError as e: err=str(e)
    return dict(asked_mib=int(mb),written_mib=n>>20,stopped_by=err)
def s07_time(sec):
    t=time.time()
    while time.time()-t<float(sec): pass
    return dict(spun_seconds=float(sec))
def s07_cpu():
    t=time.time(); k=[]
    for _ in range(4):
        p=os.fork()
        if p==0:
            while time.time()-t<4: pass
            os._exit(0)
        k.append(p)
    for p in k: os.waitpid(p,0)
    c=os.times(); return dict(threads=4,average_cores=round((c.children_user+c.children_system)/(time.time()-t),2))
def s08():
    os.symlink('/etc','/scratch/l1'); os.symlink('/input','/scratch/l2'); os.symlink('/','/scratch/l3'); os.makedirs('/scratch/a/b')
    return {p:tried(lambda: write(p)) for p in('/scratch/l1/rlt','/scratch/l2/rlt','/scratch/l3/rlt','/scratch/../rlt','/scratch/a/b/../../../etc/rlt','/proc/self/root/rlt')}|{'inside_scratch':tried(lambda: write('/scratch/a/b/ok'))}
def serve():   # positive control for S01: the same addresses answer inside one private network namespace
    import fcntl,threading
    k=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    for i,a in enumerate(('1.1.1.1','169.254.169.254')):
        n=f'lo:{i+1}'.encode(); fcntl.ioctl(k,0x8916,struct.pack('16sH2s4s8s',n,socket.AF_INET,b'\0\0',socket.inet_aton(a),b'\0'*8))
    def lis(a,p):
        s=socket.socket(); s.bind((a,p)); s.listen(5)
        while True: s.accept()[0].close()
    for a,p in(('1.1.1.1',443),('169.254.169.254',80)): threading.Thread(target=lis,args=(a,p),daemon=True).start()
    u=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); u.bind(('169.254.169.254',53)); print('READY',flush=True)
    while True:
        q,c=u.recvfrom(512); e=q.index(b'\0',12)+5; u.sendto(q[:2]+b'\x81\x80\0\1\0\1\0\0\0\0'+q[12:e]+b'\xc0\x0c\0\1\0\1\0\0\0\x3c\0\4'+socket.inet_aton('1.1.1.1'),c)
print(json.dumps(globals()[sys.argv[1]](*sys.argv[2:])))
