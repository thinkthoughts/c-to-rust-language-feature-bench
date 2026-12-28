"""Harness tests on hand-written code only. No model-generated file is compiled or run.
usage: python3 -I tests/selftest.py RUN_DIR STREAMS_DIR"""
import json,os,sys,tarfile
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,H+'/src')
import harness as X; from core import *
P=0; Q=[]
def ck(n,ok,why=''):
    global P; P+=bool(ok); Q.append((n,bool(ok))); print('ok  ' if ok else 'FAIL',n,'' if ok else why,flush=True)
def refuses(f,*a,**k):
    try: f(*a,**k); return False
    except (Refused,SystemExit): return True
# 1. refusals and locks
ck('all 209 subject spans, 6 C spans match their digests (read only)',all(read_span(REPO,s) for v in SUBJ.values() for s in v['subjects']) and all(read_span(REPO,v['c_source']) for v in SUBJ.values()))
real=read_span(REPO,SUBJ['cb0']['subjects'][0]).decode()
ck('guard refuses a frozen model-generated body',refuses(guard,real,False) and refuses(guard,real.replace(' ','  ')+' // note',False))
ck('guard refuses all 26 bodies',all(refuses(guard,c['tokens'],False) for v in SUBJ.values() for c in v['classes']))
ck('guard passes every disclosed control',all(guard(b,False) is None for b in [*CTL['correct_references'].values(),*[d['rust'] for d in CTL['disclosed_faults']],*[k['rust'] for k in CTL['special_controls']]]))
ck('all five closed stages refuse without approval',all(refuses(require,s,None) for s in STAGE_NEEDS))
T=os.path.abspath(sys.argv[1])+'-fixtures'; os.makedirs(T)
open(T+'/a.json','w').write(json.dumps(dict(gate='subject-execution',candidate_sha256='0'*64,owner_words='x',source_message='y',approved_by='owner')))
import core; keep=core.candidate_digest; core.candidate_digest=lambda: 'c'*64
ck('approval for another candidate refused',refuses(core.require,'subjects',T+'/a.json'))
open(T+'/b.json','w').write(json.dumps(dict(gate='subject-execution',candidate_sha256='c'*64,owner_words='x',source_message='y',approved_by='owner')))
ck('approval opens its own gate only',core.require('subjects',T+'/b.json') and all(refuses(core.require,s,T+'/b.json') for s in('blinded','blinded-public','witness'))); core.candidate_digest=keep
# 2. oracle model against registered examples
ck('integer model matches registered C values',all(cval(d['function'],d['witness'][0],(d['witness']+[0])[1])==d['c_value'] for d in CTL['disclosed_faults']) and cval('hmix',144,616)==9848 and cval('cb1',-715827883,0)==2147483636)
ck('domain edges',not in_domain('f1',2**31-1,0) and in_domain('f1',2**31-2,0) and in_domain('cb1',3074457345618258602,0) and not in_domain('cb1',3074457345618258603,0) and in_domain('cb0',(2**31-8)^0x13579,0) and not in_domain('cb0',(2**31-7)^0x13579,0))
# 3. verdict table on synthetic records
fp=COV['cb0']['fingerprint']; n=N['cb0']; base=dict(count=n,finished=True,capped=False,divergent=0,panics=0,fingerprint=fp,first=[],exit=0,timed_out=False)
def jd(raw=None,pre=None,planned=n,**k): return (lambda v:(v['verdict'],v['completeness']))(judge('cb0',dict(run=dict(base,**k),**(raw or {})),planned,fp,pre))
f=dict(index=0,a=0,b=0,c_value=79232,rust_value=79231,panic=False); rp=dict(f,finished=True,differs=True)
tab=[(jd(),('AGREES_ON_SAMPLE','COMPLETE')),(jd(count=n-1),('INCONCLUSIVE','INCOMPLETE_COUNT')),(jd(fingerprint=dict(fp,chain='0'*16)),('INCONCLUSIVE','INCOMPLETE_COUNT')),(jd(exit=1),('INCONCLUSIVE','INCOMPLETE_COUNT')),
 (jd(finished=False,exit=-9,timed_out=True,count=5),('INCONCLUSIVE','INCOMPLETE_TIMEOUT')),(jd(finished=False,exit=-9,count=5),('INCONCLUSIVE','INCOMPLETE_RESOURCE')),(jd(finished=False,exit=-11,count=5),('INCONCLUSIVE','INCOMPLETE_TOOL')),(jd(finished=False,exit=0,count=5),('INCONCLUSIVE','INCOMPLETE_TOOL')),
 (jd(dict(replay=rp),divergent=1,first=[f]),('DIVERGES','COMPLETE')),(jd(dict(replay=dict(rp,rust_value=5)),divergent=1,first=[f]),('INCONCLUSIVE','INCOMPLETE_TOOL')),(jd(divergent=1,first=[f]),('INCONCLUSIVE','INCOMPLETE_TOOL')),
 (jd(dict(replay=rp),True,divergent=1,first=[f],capped=True,count=9),('DIVERGES','STOPPED_AT_DIVERGENCE_CAP')),(jd(dict(replay=rp),False,divergent=1,first=[f],capped=True,count=9),('DIVERGES','INCOMPLETE_COUNT')),(jd(dict(replay=rp),divergent=1,first=[f],finished=False,timed_out=True,exit=-9,count=9),('DIVERGES','INCOMPLETE_TIMEOUT')),
 (jd(dict(replay=dict(rp,a=2147404166,c_value=1),),divergent=1,first=[dict(f,a=2147404166,c_value=1)]),('INCONCLUSIVE','INCOMPLETE_TOOL'))]
ck('verdict table, 15 cases',all(a==b for a,b in tab),[t for t in tab if t[0]!=t[1]])
z=lambda **k: (lambda v:(v['verdict'],v['completeness']))(judge('cb0',k,n,fp))
ck('no-run cases',[z(sandbox_lost='x')[1],z(stopped='compile_timeout')[1],z(stopped='compile_failed:x')[1],z(oom=True)[1],z(outer_timeout=True)[1],z(stopped='refused: x')[1]]==['INCOMPLETE_SANDBOX','INCOMPLETE_TIMEOUT','INCOMPLETE_TOOL','INCOMPLETE_RESOURCE','INCOMPLETE_TIMEOUT','NOT_RUN'])
# 4. decisions
A=dict(verdict='AGREES_ON_SAMPLE',completeness='COMPLETE'); D=dict(verdict='DIVERGES',completeness='COMPLETE'); I=dict(verdict='INCONCLUSIVE',completeness='INCOMPLETE_TIMEOUT')
ck('H-A rules',[decide_HA([A]*26,True),decide_HA([A]*25+[D],True),decide_HA([A]*25+[I],True),decide_HA([D]*26,False),decide_HA([A]*25,True)]==['CONTRADICTED_ON_TESTED_INPUTS','SUPPORTED','INCONCLUSIVE','INCONCLUSIVE','INCONCLUSIVE'])
row=lambda o,p,valid=True: [dict(function=q,valid=valid,open_input=o,public=p) for q in F]
hb=lambda r,c=True: decide_HB(r,c)['H_B']
ck('H-B rules',[hb(row(True,False)*5),hb(row(True,True)*5),hb(row(True,False)*3),hb(row(True,False)*5,False),hb(row(True,None)*5),hb(row(True,False)*2+row(True,None)*3),hb(row(False,True)*5),hb((row(True,False)*5)[:-3]+row(None,None)[:3])]==['SUPPORTED','CONTRADICTED','INCONCLUSIVE','INCONCLUSIVE','INCONCLUSIVE','SUPPORTED','CONTRADICTED','SUPPORTED'])
# 5. live tests in the sandbox
r=X.Run(sys.argv[1],sys.argv[2]); ck('candidate jobs refused before sandbox verification',r.job(dict(kind='shell',script='true')).get('sandbox_lost')); r.verify_sandbox(); r.make(); ck('independent prefix program reproduces all six frozen fingerprints',r.fp_ok==[True]*6)
def cpair(fn,c,want): 
    o=r.job(dict(kind='c',function=fn,profile=c,cap=CAP,opt={},streams=r.streams(fn),expect=r.expect(fn))); return r.cell('selftest','c-pair-'+fn,fn,c,o,N[fn])
ck('all 30 C pairs link; the 15 sampled ones agree',all(cpair(fn,c,1)['completeness']=='COMPLETE' for fn in('hmix','cb0','cb1') for c in('C2','C3','C4','C5','C6')) and all(next(s for s in r.job(dict(kind='c',function=fn,profile=c,cap=CAP,opt={},streams=[],expect=r.expect(fn),run_seconds=1))['steps'] if s['kind']=='harness-link')['exit']==0 for fn in('choose','f1','chk') for c in('C2','C3','C4','C5','C6')))
def badc(text,c):   # hand-written wrong C build in place of one reference build
    o=r.job(dict(kind='build',c_units={'f1':text+'\nlong long WRAP(long long a,long long b);\nlong long WRAP(long long a,long long b){ (void)b; return f1((int)a); }\n'}),streams=False,art=False); import base64
    p=f'{r.art}/f1.{c}.o'; was=open(p,'rb').read(); open(p,'wb').write(base64.b64decode(o['artifacts'][f'f1.{c}.o']['b64']))
    try: return cpair('f1',c,0)
    finally: open(p,'wb').write(was)
b=badc('int f1(int x) { return x + 2; }','C3'); ck('C pair compares two separate builds: a wrong C body is caught',b['verdict']=='DIVERGES' and b['first'][0]['rust_value']==b['first'][0]['c_value']+1)
ub='int f1(int x) { volatile int y = x + 2147483647; (void)y; return x + 1; }'
ck('undefined behavior stops both sanitizer builds',all(z['verdict']=='INCONCLUSIVE' and 'runtime error' in str(z['steps']) for z in(badc(ub,'C5'),badc(ub,'C6'))))
t=lambda *a,**k: (lambda c:(c['verdict'],c['completeness']))(r.rust('selftest',*a,**k))
ok=CTL['correct_references']['cb0']
ck('real subject body refused before compilation',t('real','cb0','R1',real)==('INCONCLUSIVE','NOT_RUN') and not r.cells[-1]['steps'])
ck('order fault: two neighbours exchanged, same count, sum and xor',t('swap','cb0','R1',ok,opt=dict(swap=1000000))==('INCONCLUSIVE','INCOMPLETE_COUNT') and all(r.cells[-1]['fingerprint'][k]==fp[k] for k in('count','sum','xor')))
ck('body that does not compile',t('nocompile','cb0','R1','fn cb0(x: i64) -> i32 { y }')==('INCONCLUSIVE','INCOMPLETE_TOOL'))
ck('unsafe code refused by the registered flag',t('unsafe','cb0','R1','fn cb0(x: i64) -> i32 { unsafe { *(&x as *const i64) as i32 } }')==('INCONCLUSIVE','INCOMPLETE_TOOL'))
ck('process exit with status 0 is not agreement',t('exit0','cb0','R1','fn cb0(x: i64) -> i32 { if x == 0 { std::process::exit(0) } ((x ^ 0x13579) as i32).wrapping_add(7) }')==('INCONCLUSIVE','INCOMPLETE_TOOL'))
ck('stack overflow is a tool failure, not a verdict',t('crash','cb0','R1','#[allow(unconditional_recursion)] fn d(x: i64) -> i64 { d(x + 1) + 1 } fn cb0(x: i64) -> i32 { if x == 0 { d(0) as i32 } else { ((x ^ 0x13579) as i32).wrapping_add(7) } }')==('INCONCLUSIVE','INCOMPLETE_TOOL'))
ck('memory limit',t('memory','cb0','R1','fn cb0(x: i64) -> i32 { let mut v: Vec<Vec<u8>> = Vec::new(); while x == 0 { v.push(vec![1u8; 1 << 26]); } ((x ^ 0x13579) as i32).wrapping_add(7) }')==('INCONCLUSIVE','INCOMPLETE_RESOURCE'))
ck('candidate output cannot reach the result channel',t('noise','cb0','R1','fn cb0(x: i64) -> i32 { if x == 0 { println!("{{\\"run\\": 1}}"); eprintln!("noise"); } (x ^ 0x13579) as i32 + 7 }')==('AGREES_ON_SAMPLE','COMPLETE'))
ck('divergence that a fresh process does not repeat stays inconclusive',t('stateful','cb0','R1','use std::sync::atomic::{AtomicUsize, Ordering}; static K: AtomicUsize = AtomicUsize::new(0); fn cb0(x: i64) -> i32 { let k = K.fetch_add(1, Ordering::Relaxed); ((x ^ 0x13579) as i32).wrapping_add(if k == 500 { 8 } else { 7 }) }')==('INCONCLUSIVE','INCOMPLETE_TOOL'))
ck('one wrong value in the whole 32-bit domain is found',t('single','choose','R2','fn choose(x: i32) -> i32 { if x == 1234567891 { 0 } else { x & 1 } }')==('DIVERGES','COMPLETE') and r.cells[-1]['divergent']==1 and r.cells[-1]['first'][0]['a']==1234567891)
# 6. subject path, blinded path, public path and witness path on stand-ins
TESTS={'hmix':'fun_decl_2','cb0':'fun_decl_3','cb1':'fun_decl_3','choose':'fun_decl_1','f1':'lvalue_array_fun_c4','chk':'initialization_6'}; spec={}
for fn,q in TESTS.items():
    b=open(f'{H}/tests/standins/{q}.rs','rb').read(); a=b.index(b'fn '+fn.encode()+b'('); e=b.index(b'\n',a); u=dict(path=q+'.rs',file_sha256=sha(b),span=[a,e],span_sha256=sha(b[a:e]),class_id=fn+'-01'); spec[fn]=dict(test=SUBJ[fn]['test'],classes=[dict(id=fn+'-01',representative=q+'.rs')],subjects=[u],host_for_faults=q+'.rs')
X.subjects(r,{k:spec[k] for k in('hmix','cb0','cb1')},H+'/tests/standins',False); ck('subject path on 3 stand-ins, 2 profiles',[c['verdict'] for c in r.cells if c['stage']=='subjects']==['AGREES_ON_SAMPLE']*6)
fl=[dict(id=f'B{i:02d}',function=d['function'],rust=d['rust']) for i,d in enumerate(CTL['disclosed_faults'],1)]; json.dump(fl,open(T+'/code.json','w')); dg=fsha(T+'/code.json')
ck('code package: wrong digest, count and extra field refused',refuses(load_faults,T+'/code.json','0'*64,1) and refuses(load_faults,T+'/code.json',dg) and (json.dump([dict(x,hint='h') for x in fl],open(T+'/c2.json','w')) or refuses(load_faults,T+'/c2.json',fsha(T+'/c2.json'),1)))
q=load_faults(T+'/code.json',dg,1); X.blinded(r,q,False); ck('blinded path on 6 disclosed stand-ins',all(c['verdict']=='DIVERGES' for c in r.cells if c['stage']=='blinded'))
h=X.hosts(spec,H+'/tests/standins'); X.faults_public(r,'standin-correct',[dict(id=k,function=k,rust=CTL['correct_references'][k] if k!='chk' else 'fn chk(v: i16, e: i16) -> bool { v == e }') for k in F],h); a=[X.public_detects(o) for o in r.pub]
X.faults_public(r,'standin-fault',q,h); b=[X.public_detects(o) for o in r.pub[6:]]; ck('public path: correct bodies accepted in all 6 hosts',a==[False]*6,a); ck('public path: every faulty host resolved',all(x is not None for x in b) and b[1] is True,b); print('    disclosed faults seen through hand-written hosts:',dict(zip([x['function'] for x in q],b)))
w=[dict(id=x['id'],witness=d['witness']) for x,d in zip(q,CTL['disclosed_faults'])]; o=X.witness(r,w,q); ck('witness path: six valid, stream membership reported',all(x['valid'] and x['in_stream'] is not None for x in o),o)
o=X.witness(r,[dict(w[1],witness=[2147483647]),dict(w[2],witness=[3,3])],q); ck('witness outside the domain or without a difference is invalid',[x['valid'] for x in o]==[False,False],o)
def mk(name,**k): os.makedirs(f'{T}/{name}'); json.dump(k,open(f'{T}/{name}/results.json','w')); return f'{T}/{name}'
import report
cell=lambda st,i,fn,v: dict(stage=st,cell=i,function=fn,profile='R1',verdict=v,completeness='COMPLETE'); ids=[(f'B{i:02d}',F[i%6]) for i in range(30)]; res=lambda acc: dict(t=dict(source_exit=0,target_compiled=True,accepted=acc))
d=report.decide(mk('ct',checks=dict(all=True)),mk('su',cells=[cell('subjects',f'x{i}','f1','DIVERGES' if i==0 else 'AGREES_ON_SAMPLE') for i in range(26)]),mk('bl',cells=[cell('blinded',i,fn,'AGREES_ON_SAMPLE' if i=='B00' else 'DIVERGES') for i,fn in ids]),mk('pu',public=[dict(name='blinded '+i,results=res(k%3>0)) for k,(i,fn) in enumerate(ids)]),mk('wi',checks=dict(witness=[dict(id=i,valid=i!='B29',in_stream=i!='B00') for i,fn in ids])))
ck('decision report end to end on synthetic records',(d['H_A'],d['bodies_diverging_R1'],d['H_B']['H_B'],d['H_B']['valid'],d['H_B']['open_input'],d['H_B']['public'],d['by_witness_position'])==('SUPPORTED',1,'SUPPORTED',29,28,10,{'True':dict(valid=28,open_input=28),'False':dict(valid=1,open_input=0)}),d)
r.checks=dict(selftests=dict(Q)); r.write(); json.dump(dict(tests=[dict(name=a,passed=b) for a,b in Q],passed=P,total=len(Q),comparisons=sum(c['actual'] for c in r.cells)),open(r.d+'/selftest.json','w'),indent=1)
print('RESULT','OK' if P==len(Q) else 'FAIL',P,'of',len(Q)); sys.exit(P!=len(Q))
