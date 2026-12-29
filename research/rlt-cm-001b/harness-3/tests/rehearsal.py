"""Full rehearsal of the closed stages on hand-written stand-ins, through the same commands that the real stages use:
both runs of subjects, disclosed-public, blinded and blinded-public, then the detection freeze, the witness step and the decision.
The registered subjects, host files and package digests are replaced in memory. Nothing here opens a model-generated file or a blinded package.
The two controls segments are synthetic records unless real ones are given.
usage: python3 -I tests/rehearsal.py WORK_DIR STREAMS_DIR [CAMPAIGN_WITH_REAL_CONTROLS]"""
import io,json,os,shutil,sys,tarfile
from types import SimpleNamespace as NS
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[H+'/src',H+'/tests']
import core, harness as X, negatives, sandbox as S; from core import *
T,ST=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]); REALC=sys.argv[3] if len(sys.argv)>3 else None; os.makedirs(T); Q=[]
def ck(n,ok,why=''): Q.append((n,bool(ok))); print('ok  ' if ok else 'FAIL',n,'' if ok else str(why)[:1500],flush=True)
def refuses(word,f,*a):
    try: f(*a); return False
    except (Refused,SystemExit) as e: return word in str(e)
# --- stand-in subjects: the registered identifiers and counts, with hand-written bodies
C=CTL['correct_references']; TESTS={n:v['test'].split('/')[-1] for n,v in SUBJ.items()}; K11=next(k['rust'] for k in CTL['special_controls'] if k['id']=='K11')
for n,v in SUBJ.items():
    host=f'{H}/tests/standins/{TESTS[n]}.rs'; b=open(host,'rb').read(); a=b.index(b'fn '+n.encode()+b'('); e=b.index(b'\n',a); us=[dict(path=host,file_sha256=sha(b),span=[a,e],span_sha256=sha(b[a:e]),class_id='host')]; cl=[]
    for c in v['classes']:
        body=(K11 if c['id'] in('hmix-03','hmix-04') else C[n])+f" // stand-in for {c['id']}\n"; p=f"{T}/standin-{c['id']}.rs"; open(p,'w').write(body); us.append(dict(path=p,file_sha256=sha(body),span=[0,len(body)],span_sha256=sha(body),class_id=c['id'])); cl.append(dict(id=c['id'],representative=p))
    v.update(classes=cl,subjects=us,host_for_faults=host)
assert not any('paper_experimental_results' in u['path'] for v in SUBJ.values() for u in v['subjects'])
HOST_OF.clear(); HOST_OF.update({n:h['name'] for h in hosts() for n in h['functions']}); X.guard=lambda body,opened: core.guard(body,False)      # the content lock stays on here
# --- stand-in packages: disclosed faults with variants, one that does not compile, one equal to C, one too rare for the streams
D={d['function']:d for d in CTL['disclosed_faults']}; fl=[]; ws=[]
for i in range(30):
    n=F[i%6]; d=D[n]; k=i//6; rust=d['rust']+f' // variant {k}'; w=d['witness']; r=d['fault_value']
    if (n,k)==('f1',1): rust='fn f1(x: i32) -> i32 { missing }'
    if (n,k)==('cb0',1): rust,r=C['cb0']+' // same as C',d['c_value']
    if (n,k)==('cb0',2): w=[987654321987654321]; r=0; rust='fn cb0(x: i64) -> i32 { if x == 987654321987654321 { 0 } else { ((x ^ 0x13579) as i32).wrapping_add(7) } }'
    fl.append(dict(id=f'B{i+1:02d}',function=n,rust=rust)); ws.append(dict(id=f'B{i+1:02d}',witness=w,c_value=cval(n,w[0],(w+[0])[1]),fault_result=r,kind='stand-in',expected_rarity='many'))
code,wit=T+'/code.json',T+'/witness.tar'; json.dump(fl,open(code,'w'))
def tar(p,items):
    with tarfile.open(p,'w') as t: b=json.dumps(items).encode(); m=tarfile.TarInfo('pkg/faults-witnesses.json'); m.size=len(b); t.addfile(m,io.BytesIO(b))
tar(wit,ws); RECEIPT[:]=[fsha(code),'',fsha(wit),'']
# --- manifest of the present files, kept outside the repository
if REALC: cand=verify_candidate(); man=json.load(open(os.path.join(B,core.CAND)))
else: core.CAND=T+'/CANDIDATE.json'; man=dict(image=S.pins()['image']['digest'],flags=S.flags(),files=listing()); json.dump(man,open(core.CAND,'w')); cand=verify_candidate()
camp=T+'/campaign'
if REALC:
    for k in(1,2): shutil.copytree(f'{REALC}/run{k}/controls',f'{camp}/run{k}/controls',ignore=shutil.ignore_patterns('artifacts','harness-src'))
else:
    c=negatives.Camp(T+'/synthetic'); c.d=camp; c.man,c.cand=man,cand; src={f[len('harness-3/src/'):]:h for f,h in man['files'].items() if f.startswith('harness-3/src/')}
    for k in(1,2): c.seg(k,'controls',lambda x: (x['seal'].update(harness_src=src),x['sb'].update(flags=man['flags'])))
ap={}
def approve(g,**k): ap[g]=f'{T}/{g}.json'; json.dump(dict(gate=g,candidate_sha256=cand,approved_by='owner',owner_words='REHEARSAL ON HAND-WRITTEN STAND-INS, NOT AN APPROVAL',source_message='tests/rehearsal.py',**k),open(ap[g],'w')); return ap[g]
def go(stage,run,gates,pkg=False): return X.segment(NS(stage=stage,campaign=camp,run=run,streams=ST,approval=[ap[g] for g in gates],code_package=code if pkg else None,retry=False))
one,two=approve('subject-execution'),approve('code-package-release'); s,p='subject-execution','code-package-release'
ck('stage order is enforced',refuses('earlier segment subjects',go,'disclosed-public',1,[s]))
ck('subjects refused with the wrong gate',refuses('is closed',go,'subjects',1,[p]))
for k in(1,2):
    ck(f'run {k} subjects',go('subjects',k,[s]) is False); ck(f'run {k} disclosed-public with host baselines',go('disclosed-public',k,[s]) is False)
    ck(f'run {k} blinded',go('blinded',k,[p],True) is False)
    if k==1: ck('blinded-public refused with one scope',refuses('is closed',go,'blinded-public',1,[p],True)); ck('a valid segment cannot be repeated',refuses('one retry',go,'blinded',1,[p],True))
    if k==1: ck('freeze refused while run 2 is missing',refuses('not complete',X.freeze_detection,NS(campaign=camp,code_package=code)))
    ck(f'run {k} blinded-public with host baselines',go('blinded-public',k,[s,p],True) is False)
W=lambda a,pk=wit: X.witness(NS(campaign=camp,streams=ST,approval=[a] if a else [],code_package=code,witness_package=pk)); g='witness-package-release'
ck('witness step refused before the freeze',refuses('not frozen',W,one)); X.freeze_detection(NS(campaign=camp,code_package=code)); fz=fsha(camp+'/DETECTION-FREEZE.json')
ck('witness step refused without approval, or with one for another freeze',refuses('is closed',W,None) and refuses('does not name the frozen',W,approve(g,detection_freeze_sha256='0'*64)))
good=approve(g,detection_freeze_sha256=fz); tar(T+'/other.tar',ws[:29]); ck('another witness package refused',refuses('digest differs',W,good,T+'/other.tar'))
W(good); w={x['id']:x for x in json.load(open(camp+'/witness/results.json'))['witness']}; by=lambda n,k: next(f['id'] for i,f in enumerate(fl) if (f['function'],i//6)==(n,k))
ck('witness classes: 28 valid, one does not compile, one equals C',(sum(x['validity']=='valid' for x in w.values()),w[by('f1',1)]['why'],w[by('cb0',1)]['why'])==(28,'fault does not compile under R1','no difference from C'),[(i,x['validity'],x['why']) for i,x in w.items()])
ck('no difference from the author record',all(not x['differs_from_author'] for x in w.values()),[x for x in w.values() if x['differs_from_author']][:2]); ck('rare witness marked outside the stream',w[by('cb0',2)]['in_stream'] is False and w[by('cb0',0)]['in_stream'] is True)
d=decide(camp,cand,load_faults(code,RECEIPT[0]),RECEIPT[0],RECEIPT[2]); json.dump(d,open(T+'/decision.json','w'),indent=1); r={x['id']:x for x in d.get('rows',[])}
ck('decision reached from both runs',d['status']=='DECIDED' and d['H_A']=='SUPPORTED' and d['bodies_diverging_R1']==2 and d['H_B']['valid']==28 and d['H_B']['open_input']==27 and r[by('cb0',2)]['open_input'] is False,d)
ck('all five baselines accepted in both public segments',all(v[0]=='accepted' for q in d.get('host_baselines',{}).values() for v in q.values()),d.get('host_baselines'))
# --- a program changed after the freeze must not be replayed as if it were the frozen one
a=camp+'/run1/blinded/artifacts/'+by('hmix',0)+'.R1.cell'; was=open(a,'rb').read(); shutil.copy(camp+'/run1/blinded/artifacts/'+by('cb0',0)+'.R1.cell',a); q=X.Run(T+'/tamper',ST,'selftest'); q.verify_sandbox(); fs=load_faults(code,RECEIPT[0]); x=X.witness_replays(q,[y for y in ws if y['id']==by('hmix',0)],fs,camp+'/run1/blinded/artifacts',X.build_states(camp,fs))[0]; open(a,'wb').write(was); q.clock(0,True)
ck('replaced program is refused and left unresolved',(x['build'],x['validity'],x['replay'])==('unavailable','unresolved',None),x)
json.dump(dict(note='hand-written stand-ins only; these outcomes say nothing about the benchmark',controls_segments='real' if REALC else 'synthetic',candidate_sha256=cand,tests=[dict(name=n,passed=o) for n,o in Q],passed=sum(o for _,o in Q),total=len(Q),comparisons=sum(c['actual'] for k in(1,2) for s in STAGES if s!='controls' for c in json.load(open(seg_dir(camp,k,s)+'/results.json'))['cells'])),open(T+'/rehearsal.json','w'),indent=1)
print('RESULT','OK' if all(o for _,o in Q) else 'FAIL',sum(o for _,o in Q),'of',len(Q)); sys.exit(not all(o for _,o in Q))
