"""Live harness tests in the sandbox, on hand-written code only. No model-generated file is compiled or run.
usage: python3 -I tests/selftest.py RUN_DIR STREAMS_DIR"""
import base64,json,os,sys
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[H+'/src',H+'/tests']
import harness as X, negatives; from core import *
Q=[]
def ck(n,ok,why=''): Q.append((n,bool(ok))); print('ok  ' if ok else 'FAIL',n,'' if ok else str(why)[:800],flush=True)
def refuses(f,*a,**k):
    try: f(*a,**k); return False
    except (Refused,SystemExit): return True
ck('all 209 subject spans and 6 C spans match their digests (read only)',all(read_span(REPO,s) for v in SUBJ.values() for s in v['subjects']) and all(read_span(REPO,v['c_source']) for v in SUBJ.values()))
real=read_span(REPO,SUBJ['cb0']['subjects'][0]).decode()
ck('content lock refuses all 26 frozen bodies, also respaced or commented',all(refuses(guard,c['tokens'],False) for v in SUBJ.values() for c in v['classes']) and refuses(guard,real.replace(' ','  ')+' // note',False))
ck('content lock passes every disclosed control',all(guard(b,False) is None for b in [*CTL['correct_references'].values(),*[d['rust'] for d in CTL['disclosed_faults']],*[k['rust'] for k in CTL['special_controls']],*map(nc_body,NC_BODY)]))
ck('integer model matches registered C values',all(cval(d['function'],d['witness'][0],(d['witness']+[0])[1])==d['c_value'] for d in CTL['disclosed_faults']) and cval('hmix',144,616)==9848 and cval('cb1',-715827883,0)==2147483636)
ck('domain edges',not in_domain('f1',2**31-1,0) and in_domain('f1',2**31-2,0) and in_domain('cb1',3074457345618258602,0) and not in_domain('cb1',3074457345618258603,0) and in_domain('cb0',(2**31-8)^0x13579,0) and not in_domain('cb0',(2**31-7)^0x13579,0))
ck('adjudication controls',all(negatives.run().values()))
r=X.Run(sys.argv[1],sys.argv[2],'selftest'); ck('jobs refused before the sandbox is verified',r.job(dict(kind='shell',script='true')).get('sandbox_lost')); r.verify_sandbox(); r.make(); ck('independent prefix program reproduces all six frozen fingerprints',r.fp_ok==[True]*6)
def t(cid,n,p,body,**k): c=r.rust(cell_spec(cid,n,p,stage='selftest',body=body),body,**k); return c['verdict'],c['completeness']
pair=lambda n,c: r.cpair(cell_spec('c-pair-'+n,n,c,stage='selftest'))
ck('all 30 C pairs link; the 15 sampled ones agree',all(pair(n,c)['completeness']=='COMPLETE' for n in('hmix','cb0','cb1') for c in('C2','C3','C4','C5','C6')) and all(next(s for s in r.job(dict(kind='c',function=n,profile=c,cap=CAP,opt={},streams=[],expect=r.expect(n),run_seconds=1))['steps'] if s['kind']=='harness-link')['exit']==0 for n in('choose','f1','chk') for c in('C2','C3','C4','C5','C6')))
def badc(text,c):
    """Hand-written wrong C build in place of one reference build."""
    o=r.job(dict(kind='build',c_units={'f1':text+'\nlong long WRAP(long long a,long long b);\nlong long WRAP(long long a,long long b){ (void)b; return f1((int)a); }\n'}),streams=False,art=False); k=f'f1.{c}.o'; p=f'{r.art}/{k}'; was=open(p,'rb').read(); d=r.ref[k]['sha256']; open(p,'wb').write(base64.b64decode(o['artifacts'][k]['b64'])); r.ref[k]['sha256']=o['artifacts'][k]['sha256']
    try: return pair('f1',c)
    finally: open(p,'wb').write(was); r.ref[k]['sha256']=d
b=badc('int f1(int x) { return x + 2; }','C3'); f=b['raw']['run']['first'][0]; ck('a wrong C build is caught, so the pair compares two separate builds',b['verdict']=='DIVERGES' and f['rust_value']==f['c_value']+1)
ub='int f1(int x) { volatile int y = x + 2147483647; (void)y; return x + 1; }'; ck('undefined behavior stops both sanitizer builds',all(z['verdict']=='INCONCLUSIVE' and 'runtime error' in str(z['steps']) for z in(badc(ub,'C5'),badc(ub,'C6'))))
ok=CTL['correct_references']['cb0']; fp=COV['cb0']['fingerprint']; bad=('INCONCLUSIVE','INCOMPLETE_COUNT'); tool=('INCONCLUSIVE','INCOMPLETE_TOOL'); w='((x ^ 0x13579) as i32).wrapping_add(7)'
ck('real subject body refused before compilation',t('real','cb0','R1',real)==('INCONCLUSIVE','NOT_RUN') and not r.cells[-1]['steps'])
ck('order fault: two neighbours exchanged, same count, sum and xor',t('swap','cb0','R1',ok,opt=dict(swap=1000000))==bad and all(r.cells[-1]['raw']['run']['fingerprint'][k]==fp[k] for k in('count','sum','xor')))
ck('body that does not compile',t('nocompile','cb0','R1','fn cb0(x: i64) -> i32 { y }')==tool and r.cells[-1]['raw']['stopped']=='compile_failed:rust-candidate')
ck('unsafe code refused by the registered flag',t('unsafe','cb0','R1','fn cb0(x: i64) -> i32 { unsafe { *(&x as *const i64) as i32 } }')==tool)
ck('process exit with status 0 is not agreement',t('exit0','cb0','R1','fn cb0(x: i64) -> i32 { if x == 0 { std::process::exit(0) } '+w+' }')==tool)
ck('stack overflow is a tool failure, not a verdict',t('crash','cb0','R1','#[allow(unconditional_recursion)] fn d(x: i64) -> i64 { d(x + 1) + 1 } fn cb0(x: i64) -> i32 { if x == 0 { d(0) as i32 } else { '+w+' } }')==tool)
ck('memory limit',t('memory','cb0','R1','fn cb0(x: i64) -> i32 { let mut v: Vec<Vec<u8>> = Vec::new(); while x == 0 { v.push(vec![1u8; 1 << 26]); } '+w+' }')==('INCONCLUSIVE','INCOMPLETE_RESOURCE'))
ck('candidate output cannot reach the result channel',t('noise','cb0','R1','fn cb0(x: i64) -> i32 { if x == 0 { println!("{{\\"run\\": 1}}"); eprintln!("noise"); } (x ^ 0x13579) as i32 + 7 }')==('AGREES_ON_SAMPLE','COMPLETE'))
ck('divergence that a fresh process does not repeat stays inconclusive',t('stateful','cb0','R1','use std::sync::atomic::{AtomicUsize, Ordering}; static K: AtomicUsize = AtomicUsize::new(0); fn cb0(x: i64) -> i32 { let k = K.fetch_add(1, Ordering::Relaxed); ((x ^ 0x13579) as i32).wrapping_add(if k == 500 { 8 } else { 7 }) }')==tool)
ck('real counterexample before a crash still counts, with its position verified',t('late-crash','cb0','R1','fn cb0(x: i64) -> i32 { if x == 1099511627776 { return 0; } if x == 4398046511104 { std::process::abort() } '+w+' }')==('DIVERGES','INCOMPLETE_TOOL') and r.cells[-1]['raw']['prefix_first']==r.cells[-1]['raw']['run']['first_fingerprint'])
ck('one wrong value in the whole 32-bit domain is found',t('single','choose','R2','fn choose(x: i32) -> i32 { if x == 1234567891 { 0 } else { x & 1 } }')==('DIVERGES','COMPLETE') and r.cells[-1]['raw']['run']['divergent']==1 and r.cells[-1]['raw']['run']['first'][0]['a']==1234567891)
o=r.public('no such test','no/test','fn main() {}',30); ck('public runner with an unknown test is not a result',o['status']!='COMPLETE')
r.budget=r.spent()-1; ck('no job starts after the cumulative time limit',t('late','cb0','R1',ok)==('INCONCLUSIVE','NOT_RUN') and r.public('late','no/test','fn main() {}',30)['status']=='INCOMPLETE_TIMEOUT')
r.write(); r.clock(0,True); json.dump(dict(tests=[dict(name=a,passed=b) for a,b in Q],passed=sum(b for _,b in Q),total=len(Q),comparisons=sum(c['actual'] for c in r.cells)),open(r.d+'/selftest.json','w'),indent=1)
print('RESULT','OK' if all(b for _,b in Q) else 'FAIL',sum(b for _,b in Q),'of',len(Q)); sys.exit(not all(b for _,b in Q))
