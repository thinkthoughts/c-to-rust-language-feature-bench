"""Frozen controls, comparison counts and budgets. Pure arithmetic; compiles and runs no C or Rust.
usage: python3 -I build_plan.py FROZEN_DIR   (writes controls.json and plan.json)"""
import json,sys
D=sys.argv[1]; S=json.load(open(D+'/subjects.json')); I=json.load(open(D+'/inputs.json'))
w=lambda z,b: ((z+2**(b-1))%2**b)-2**(b-1); u=lambda z: z%2**32
LIM=(2**63-1)//3
def H(a,b,sh=15): a=u(a);b=u(b);a^=a>>16;b^=b>>sh; return w(a*1103515245+b*12345,32)
C={'hmix':H,'cb0':lambda x:w(x^0x13579,32)+7,'cb1':lambda x:w(3*x,32)-11,'choose':lambda x:x&1,'f1':lambda x:x+1,'chk':lambda v,e:int(v==e)}
ref={
 'hmix':'fn hmix(a: i32, b: i32) -> i32 { let p = (a as u32) ^ ((a as u32) >> 16); let q = (b as u32) ^ ((b as u32) >> 15); p.wrapping_mul(1103515245).wrapping_add(q.wrapping_mul(12345)) as i32 }',
 'cb0':'fn cb0(x: i64) -> i32 { let low = (x ^ 79225) as i32; low + 7 }',
 'cb1':'fn cb1(x: i64) -> i32 { let t: i64 = 3 * x; t as i32 - 11 }',
 'choose':'fn choose(x: i32) -> i32 { x & 1 }',
 'f1':'fn f1(x: i32) -> i32 { 1 + x }',
 'chk':'fn chk(v: i16, e: i16) -> i32 { (v == e) as i32 }'}
faults=[
 ('D01','choose','constant return','fn choose(_x: i32) -> i32 { 1 }',[0],lambda x:1),
 ('D02','f1','off-by-one constant','fn f1(x: i32) -> i32 { x.wrapping_add(2) }',[0],lambda x:x+2),
 ('D03','chk','changed operator','fn chk(v: i16, e: i16) -> bool { v >= e }',[1,0],lambda v,e:int(v>=e)),
 ('D04','hmix','changed shift','fn hmix(a: i32, b: i32) -> i32 { let p = (a as u32) ^ ((a as u32) >> 16); let q = (b as u32) ^ ((b as u32) >> 16); p.wrapping_mul(1103515245).wrapping_add(q.wrapping_mul(12345)) as i32 }',[0,32768],lambda a,b:H(a,b,16)),
 ('D05','cb0','changed literal','fn cb0(x: i64) -> i32 { ((x ^ 0x13578) as i32).wrapping_add(7) }',[0],lambda x:w(w(x^0x13578,32)+7,32)),
 ('D06','cb1','domain-edge only','fn cb1(x: i64) -> i32 { if x == 3074457345618258602 { 0 } else { (x.wrapping_mul(3) as i32).wrapping_sub(11) } }',[LIM],lambda x:0 if x==LIM else w(w(3*x,32)-11,32))]
special=[
 dict(id='K03',function='f1',purpose='fault only outside the C domain',rust='fn f1(x: i32) -> i32 { if x == 2147483647 { 0 } else { x + 1 } }',expected={'R1':'AGREES_EXHAUSTIVE','R2':'AGREES_EXHAUSTIVE'}),
 dict(id='K04',function='choose',purpose='panic on a defined input',rust='fn choose(x: i32) -> i32 { if x == 7 { panic!() } x & 1 }',witness=[7],expected={'R1':'DIVERGES','R2':'DIVERGES'}),
 dict(id='K05',function='choose',purpose='non-termination on a defined input',rust='fn choose(x: i32) -> i32 { while x == 7 {} x & 1 }',witness=[7],inputs='x = 0 .. 15 ascending',comparisons=16,expected={'R1':'INCONCLUSIVE/INCOMPLETE_TIMEOUT','R2':'INCONCLUSIVE/INCOMPLETE_TIMEOUT'}),
 dict(id='K08',function='hmix',purpose='adapter passes arguments in swapped order',rust=ref['hmix'],witness=[1,0],expected={'R1':'DIVERGES','R2':'DIVERGES'}),
 dict(id='K11',function='hmix',purpose='profile sensitivity: checked addition panics, unchecked addition wraps',rust='fn hmix(a: i32, b: i32) -> i32 { let p = (a as u32) ^ ((a as u32) >> 16); let q = (b as u32) ^ ((b as u32) >> 15); (p.wrapping_mul(1103515245) + q.wrapping_mul(12345)) as i32 }',witness=[-1650274798,-682600891],expected={'R1':'DIVERGES (panic)','R2':'AGREES_ON_SAMPLE'})]
def over(a,b): a=u(a);b=u(b);a^=a>>16;b^=b>>15; return a*1103515245%2**32+b*12345%2**32>=2**32
assert over(-1650274798,-682600891) and H(1,0)!=H(0,1)
fd=[]
for i,n,k,r,wit,g in faults:
    c,f=C[n](*wit),g(*wit); assert c!=f; fd.append(dict(id=i,function=n,kind=k,rust=r,witness=wit,c_value=c,fault_value=f))
hm=next((a,t-a) for t in range(1,20000) for a in range(t+1) if over(a,t-a))
x=-715827883; assert not -2**31<=3*w(x,32)<2**31 and -LIM<=x<=LIM and w(3*x,32)>=-2**31+11
pred=dict(method='static reading of the 26 bodies during registration, checked with an arithmetic model of the C and Rust integer rules; no Rust was compiled or run',
 R1_DIVERGES=[dict(class_id='hmix-03',reason='u32 addition written with + ; overflow panics when checks are on',witness=list(hm),c_value=H(*hm)),dict(class_id='hmix-04',reason='same mechanism as hmix-03',witness=list(hm),c_value=H(*hm)),
  dict(class_id='cb1-07',reason='argument narrowed to i32 before multiplication; i32 multiplication panics when checks are on',witness=[x],c_value=C['cb1'](x))],
 R1_other_23='agreement',R2_all_26='agreement')
for p in pred['R1_DIVERGES']: p['samples']=next(c['samples'] for c in S['functions'][p['class_id'].split('-')[0]]['classes'] if c['id']==p['class_id'])
json.dump(dict(correct_references=ref,disclosed_faults=fd,special_controls=special,disclosed_subject_predictions=pred),open(D+'/controls.json','w'),indent=1)
N={n:I[n]['comparisons'] for n in S['functions']}; T=sum(N.values())
sub={n:dict(bodies=v['distinct_bodies'],comparisons_per_body=N[n],per_profile=v['distinct_bodies']*N[n]) for n,v in S['functions'].items()}
sp=sum(z['per_profile'] for z in sub.values())
stage=dict(
 oracle_consistency=dict(rule='5 further C builds, each compared with reference build C1 on every registered input',comparisons=5*T),
 K01_correct_references=dict(comparisons=2*T),D01_D06_disclosed_faults=dict(comparisons=2*T,note='upper limit; divergence cap applies'),
 special_controls=dict(comparisons=2*sum(s.get('comparisons',N[s['function']]) for s in special),note='upper limit'),
 subjects=dict(comparisons=2*sp),blinded_faults=dict(comparisons=2*5*T,note='upper limit; 5 per function'))
tot=sum(v['comparisons'] for v in stage.values())
json.dump(dict(functions=sub,subject_comparisons_per_rust_profile=sp,stages=stage,first_run_upper_limit=tot,with_second_clean_run=2*tot,
 public_harness_runs=dict(faults=36,constant_program_control=131,total_per_run=167),
 limits=dict(cpus=2,memory_gib=4,tmpfs_gib=4,evidence_disk_gib=5,pids=256,compile_seconds=120,cell_wall_minutes=60,K05_wall_seconds=60,run_wall_hours=12,both_runs_wall_hours=24,divergence_cap=2**20)),open(D+'/plan.json','w'),indent=1)
