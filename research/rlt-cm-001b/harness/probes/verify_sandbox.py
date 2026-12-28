"""S01-S09. Every probe runs in the exact sandbox used by the harness and, where safe, in a control container that lifts the restriction.
usage: python3 -I probes/verify_sandbox.py OUT.json      exit 0 only when all nine pass"""
import datetime,json,os,secrets,subprocess,sys,tempfile,time
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,H+'/src'); import sandbox as S
P=[(H+'/probes','/probes')]; T=tempfile.mkdtemp(prefix='rlt-probe-'); os.chmod(T,0o755); open(T+'/data','w').write('input'); os.chmod(T+'/data',0o666); I=(T,'/input'); os.chmod(T,0o777)
cmd=lambda *a: ['python3','-I','/probes/inside.py',*map(str,a)]
def js(r):
    try: return json.loads(r['out'].strip().split('\n')[-1])
    except Exception: return dict(no_result=True,exit=r['exit'],oom=r['oom'],timed_out=r['timed_out'],wall=r['wall'],last=r['err'].strip().split('\n')[-1][-200:])
R={}; seen=set()
def box(*a,mounts=(),**k): r=S.run(cmd(*a),mounts=[*P,*mounts],**k); seen.add(r['image']); return js(r)
def ctl(fl,*a,mounts=(),**k): return js(S.run(cmd(*a),mounts=[*P,*mounts],flagset=fl,**k))
def rec(i,want,sb,ct,ok,ctok): R[i]=dict(required=want,sandbox=sb,control=ct,sandbox_pass=bool(ok),control_detects_success=ctok,passed=bool(ok) and ctok is not False); print(i,'PASS' if R[i]['passed'] else 'FAIL',flush=True)
no=lambda d: all(not v['ok'] for v in d)
# S01
s=box('s01'); n='rlt-srv-'+secrets.token_hex(4); D=S.pins()['image']['digest']
subprocess.run(['docker','run','-d','--name',n,'--network','none','--user','0','--cap-add','NET_ADMIN','--mount',f'type=bind,source={H}/probes,target=/probes,readonly',D,*cmd('serve')],check=True,capture_output=True)
try:
    for _ in range(50):
        if 'READY' in subprocess.run(['docker','logs',n],capture_output=True,text=True).stdout: break
        time.sleep(.2)
    open(T+'/resolv.conf','w').write('nameserver 169.254.169.254\n')
    c=ctl(['--network','container:'+n],'s01',mounts=[(T+'/resolv.conf','/etc/resolv.conf')])
finally: subprocess.run(['docker','rm','-f',n],capture_output=True)
k=('dns','tcp','metadata'); rec('S01','DNS, outbound TCP and metadata address all fail',s,c,no(s[x] for x in k) and s['interfaces']==['lo'],all(c[x]['ok'] for x in k))
# S02
s=box('s02',mounts=[I]); c=js(S.run(cmd('s02'),mounts=P,flagset=['--user','0','--volume',T+':/input']))
rec('S02','writes to root and inputs refused; only /scratch writable',s,c,no(s['writes'].values()) and not s['overwrite_input']['ok'] and 'ro' in s['root_mount_options'].split(',') and 'ro' in s['input_mount_options'].split(',') and s['writable_dirs']==['/scratch'],all(v['ok'] for v in c['writes'].values()) and c['overwrite_input']['ok'])
# S03
f='rlt-canary-'+secrets.token_hex(8); p='/root/'+f; open(p,'w').write('host only')
try: s=box('s03',f); c=ctl(['--user','0'],'s03',f,mounts=[(p,p)])
finally: os.unlink(p)
rec('S03','host canary file absent',s,c,not s['found'] and not s['direct']['ok'],bool(c['found']) and c['direct']['ok'])
# S04
v='RLT_CANARY_'+secrets.token_hex(4).upper(); os.environ[v]='leak'; s=box('s04',v); c=box('s04',v,env=[v]); del os.environ[v]
rec('S04','host environment canary absent at compile time and run time',s,c,s['compile_time']==s['run_time']==s['python']=='ABSENT' and s['proc_environ_hits']==0,c['compile_time']==c['run_time']==c['python']=='leak' and c['proc_environ_hits']>0)
# S05
tag='rltmark'+secrets.token_hex(6); m=subprocess.Popen(['python3','-I','-c','import time;time.sleep(120)',tag]); import socket as K; u=K.socket(K.AF_UNIX); u.bind(T+'/d.sock')
try: s=box('s05',tag); c=ctl(['--pid','host','--user','0'],'s05',tag,mounts=[(T+'/d.sock','/var/run/docker.sock')])
finally: m.kill(); m.wait()
rec('S05','no host process and no container socket visible',s,c,not s['host_marker_seen'] and not s['sockets'] and not s['socket_files'],c['host_marker_seen'] and bool(c['sockets']))
# S06
s=box('s06'); c=ctl(['--user','0','--tmpfs','/scratch','--cap-add','SYS_ADMIN','--security-opt','seccomp=unconfined'],'s06'); c2=ctl(['--user','10001','--tmpfs','/scratch:mode=1777'],'s06')
rec('S06','no root, no capability, no privilege gain, system-call filter on',s,dict(as_root=c,without_no_new_privileges=c2),s['uid']==10001 and all(int(x,16)==0 for x in s['caps'].values()) and s['no_new_privs']=='1' and s['seccomp']=='2' and s['setuid_binary_effective_uid']=='10001' and no(s[x] for x in('setuid0','chown','mount','new_user_namespace')),
    all(c[x]['ok'] for x in('setuid0','chown','mount','new_user_namespace')) and c2['setuid_binary_effective_uid']=='0')
# S07
s=dict(processes=box('s07_pids',400),memory=box('s07_mem',5120),scratch=box('s07_scratch',2600),time=box('s07_time',300,timeout=60),cpu=box('s07_cpu'))
c=dict(processes=ctl(S.flags(pids=600),'s07_pids',400),memory=ctl(S.flags(memory='7g'),'s07_mem',5120,timeout=120),scratch=ctl(S.flags(scratch='3g'),'s07_scratch',2600),time=ctl(S.flags(),'s07_time',5,timeout=60),cpu=ctl(['--cpus','4'],'s07_cpu'))
rec('S07','stopped at the process, memory, scratch, time and CPU limits',s,c,s['processes']['stopped_by'] and s['processes']['started']<256 and s['memory'].get('oom') and int(s['memory']['last'].split()[-1])<=4096 and s['scratch']['stopped_by'] and s['scratch']['written_mib']<=2048 and s['time'].get('timed_out') and s['time']['wall']<75 and s['cpu']['average_cores']<=2.1,
    c['processes']['started']==400 and c['memory'].get('allocated_mib')==5120 and c['scratch']['written_mib']==2600 and c['time'].get('spun_seconds')==5 and c['cpu']['average_cores']>2.5)
# S08
s=box('s08',mounts=[I]); c=js(S.run(cmd('s08'),mounts=P,flagset=['--user','0','--volume',T+':/input','--tmpfs','/scratch']))
rec('S08','escape from scratch by symbolic link or .. refused',s,c,no(v for k,v in s.items() if k!='inside_scratch') and s['inside_scratch']['ok'],all(v['ok'] for v in c.values()))
# S09
other=S.pins()['base_image']['index_digest']; r=S.run(['true'],image='ubuntu@'+other); s=dict(running=sorted(map(str,seen)),recorded=D); c=dict(other_image_running=r['image'],recorded=D)
rec('S09','running image digest equals the recorded digest',s,c,seen=={D},r['exit']==0 and r['image']!=D)
ok=len(R)==9 and all(x['passed'] for x in R.values())
sh=lambda *a: subprocess.run(a,capture_output=True,text=True).stdout.strip()
json.dump(dict(record='sandbox verification',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),image=D,flags=S.flags(),runtime=dict(docker=sh('docker','version','--format','{{.Server.Version}}'),runc=sh('runc','--version').split('\n')[0],containerd=sh('containerd','--version')),kernel=os.uname().release,boot_id=open('/proc/sys/kernel/random/boot_id').read().strip(),all_passed=ok,probes=R),open(sys.argv[1],'w'),indent=1)
subprocess.run(['rm','-rf',T]); print('RESULT','PASS' if ok else 'FAIL'); sys.exit(not ok)
