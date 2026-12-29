"""One definition of the sandbox, used by every probe and every cell. Trusted host-side code."""
import json,os,subprocess,threading,time,uuid
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def pins(): return json.load(open(os.path.join(HERE,'environment.json')))
LIM=dict(cpus='2',memory='4g',pids=256,scratch='2g')      # scratch is stricter than the registered 4 GiB: see Amendment-002, D3
def flags(scratch=LIM['scratch'],memory=LIM['memory'],pids=LIM['pids']):
    return ['--network','none','--user','10001:10001','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
      '--ipc','none','--pids-limit',str(pids),'--memory',memory,'--memory-swap',memory,'--cpus',LIM['cpus'],'--ulimit','core=0',
      '--tmpfs',f'/scratch:rw,exec,nosuid,nodev,size={scratch},mode=0700,uid=10001,gid=10001','--tmpfs','/dev/mqueue:ro,size=4k','--log-driver','none']
def run(cmd,mounts=(),image=None,flagset=None,timeout=60,env=(),stdin=None,extra=()):
    """Start one container, stop it at the time limit. Returns stdout, stderr, exit code, timed_out, oom, image digest, wall time."""
    name='rlt-'+uuid.uuid4().hex[:12]; image=image or pins()['image']['digest']; f=flags() if flagset is None else flagset
    a=['docker','run','-i' if stdin is not None else '--init','--name',name,*f,*extra]
    for h,c in mounts: a+=['--mount',f'type=bind,source={h},target={c},readonly']
    for e in env: a+=['-e',e]
    t=time.time(); p=subprocess.Popen(a+[image,*cmd],stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try: o,e=p.communicate(stdin,timeout=timeout); to=False
    except subprocess.TimeoutExpired:
        to=True; subprocess.run(['docker','kill',name],capture_output=True); o,e=p.communicate()
    w=time.time()-t
    ins=subprocess.run(['docker','inspect',name],capture_output=True,text=True); q=json.loads(ins.stdout or '[]')
    subprocess.run(['docker','rm','-f','-v',name],capture_output=True)
    d=q[0] if q else {}
    return dict(out=o.decode('utf-8','replace'),err=e.decode('utf-8','replace'),exit=p.returncode,timed_out=to,oom=bool(d.get('State',{}).get('OOMKilled')),image=d.get('Image'),wall=round(w,3))
