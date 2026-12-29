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
    for k in(1,2): shutil.copytree(f'{REALC}/run{k}/controls',f'{camp}/run{k}/controls')
else:
    c=negatives.Camp(T+'/synthetic'); c.d=camp; c.man,c.cand=man,cand; c.src={f:open(H+'/src/'+f).read() for f in tree(H+'/src') if '__pycache__' not in f}
    q=X.Run(T+'/references',ST,'selftest'); q.verify_sandbox(); q.make(); q.clock(0,True); c.refs={n:open(f'{q.art}/{n}','rb').read() for n in sorted(REF_NAMES)}      # real C reference builds, as in every other segment
    for k in(1,2): c.seg(k,'controls')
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
ck('witness step valid by its own check',W(good) is False); w={x['id']:x for x in json.load(open(camp+'/witness/results.json'))['witness']}; by=lambda n,k: next(f['id'] for i,f in enumerate(fl) if (f['function'],i//6)==(n,k))
ck('witness classes: 28 valid, one does not compile, one equals C',(sum(x['validity']=='valid' for x in w.values()),w[by('f1',1)]['why'],w[by('cb0',1)]['why'])==(28,'fault does not compile under R1','no difference from C'),[(i,x['validity'],x['why']) for i,x in w.items()])
ck('no difference from the author record',all(not x['differs_from_author'] for x in w.values()),[x for x in w.values() if x['differs_from_author']][:2]); ck('rare witness marked outside the stream',w[by('cb0',2)]['in_stream'] is False and w[by('cb0',0)]['in_stream'] is True)
fq=load_faults(code,RECEIPT[0]); DEC=lambda: decide(camp,cand,fq,RECEIPT[0],open_witness_package(wit,RECEIPT[2],[f['id'] for f in fq]),RECEIPT[2],stream_position(ST)); d=DEC(); json.dump(d,open(T+'/decision.json','w'),indent=1); r={x['id']:x for x in d.get('rows',[])}
ck('decision reached from both runs',d['status']=='DECIDED' and d['H_A']=='SUPPORTED' and d['bodies_diverging_R1']==2 and d['H_B']['valid']==28 and d['H_B']['open_input']==27 and r[by('cb0',2)]['open_input'] is False,d)
ck('all five baselines accepted in both public segments',all(v[0]=='accepted' for q in d.get('host_baselines',{}).values() for v in q.values()),d.get('host_baselines'))
# --- R06-R08 on the real files of this rehearsal: change one thing, decide, put it back
def broken(name,word,path,change):
    was=open(path,'rb').read() if os.path.exists(path) else None; mode=os.stat(path).st_mode if was is not None else None; change(path); z=DEC(); ck(name,z['status']=='REFUSED' and z['H_A']==z['H_B']=='INCONCLUSIVE' and any(word in p for p in z['problems']),z['problems'][:3])
    os.path.exists(path) and os.unlink(path)
    if was is not None: open(path,'wb').write(was); os.chmod(path,mode)
flip=lambda p: (lambda b: open(p,'r+b').write(bytes([b[0]^1])))(open(p,'rb').read(1)); new=lambda p: open(p,'w').write('x'); b1=by('hmix',0)
for k in(1,2):
    broken(f'R06 run {k}: executable changed after the freeze','a sealed artifact changed',f'{camp}/run{k}/blinded/artifacts/{b1}.R1.cell',flip); broken(f'R06 run {k}: reference object changed','a sealed artifact changed',f'{camp}/run{k}/subjects/artifacts/cb1.C1.o',flip)
    broken(f'R06 run {k}: harness copy changed','a sealed harness copy changed',f'{camp}/run{k}/blinded-public/harness-src/core.py',flip); broken(f'R06 run {k}: executable missing','a sealed artifact changed',f'{camp}/run{k}/subjects/artifacts/f1-01.R2.cell',os.unlink); broken(f'R06 run {k}: file added','a sealed file changed',f'{camp}/run{k}/disclosed-public/extra.json',new)
broken('R06 witness program changed','witness: a sealed artifact changed',f'{camp}/witness/artifacts/{b1}.R1.cell',flip); broken('R06 witness harness copy changed','witness: a sealed harness copy changed',f'{camp}/witness/harness-src/driver.c',flip)
def resealed(name,word,rec,edit):
    """Edit one witness record and seal it again, so only the content can give it away."""
    d=camp+'/witness/'; was={f:open(d+f).read() for f in(rec,'segment.json')}; q=json.loads(was[rec]); edit(q); json.dump(q,open(d+rec,'w')); g=json.loads(was['segment.json']); g['files'][rec]=fsha(d+rec); json.dump(g,open(d+'segment.json','w')); z=DEC(); [open(d+f,'w').write(t) for f,t in was.items()]
    ck(name,z['status']=='REFUSED' and any(word in p for p in z['problems']),z['problems'][:3])
w0=lambda q: next(x for x in q['witness'] if x['id']==b1)
resealed('R07 witness sandbox: wrong image and flags','image or flags differ','sandbox.json',lambda q: q.update(image='wrong',flags=['wrong'])); resealed('R07 witness sandbox: network was reachable under a success flag','probe S01 did not pass','sandbox.json',lambda q: q['probes']['S01']['sandbox']['tcp'].update(ok=True)); resealed('R07 witness sandbox: one probe only','not exactly the nine probes','sandbox.json',lambda q: q.update(probes=dict(S01=q['probes']['S01'])))
resealed('R08 equal values recorded as a valid witness','does not follow from its record','results.json',lambda q: w0(q)['replay'].update(rust_value=w0(q)['replay']['c_value'])); resealed('R08 build digest edited','differs from the frozen detection results','results.json',lambda q: w0(q).update(program_sha256='0'*64)); resealed('R08 stream position edited','stream position','results.json',lambda q: w0(q).update(in_stream=not w0(q)['in_stream']))
z=DEC(); ck('everything put back: decided again, with the same rows',z['status']=='DECIDED' and z['rows']==d['rows'],z['problems'][:3])
# --- a program changed after the freeze must not be replayed as if it were the frozen one
a=camp+'/run1/blinded/artifacts/'+by('hmix',0)+'.R1.cell'; was=open(a,'rb').read(); shutil.copy(camp+'/run1/blinded/artifacts/'+by('cb0',0)+'.R1.cell',a); q=X.Run(T+'/tamper',ST,'selftest'); q.verify_sandbox(); fs=load_faults(code,RECEIPT[0]); x=X.witness_replays(q,[y for y in ws if y['id']==by('hmix',0)],fs,camp+'/run1/blinded/artifacts',build_states(*(json.load(open(seg_dir(camp,k,'blinded')+'/results.json'))['cells'] for k in(1,2)),fs))[0]; open(a,'wb').write(was); q.clock(0,True)
ck('replaced program is refused and left unresolved',(x['build'],x['validity'],x['replay'])==('unavailable','unresolved',None),x)
json.dump(dict(note='hand-written stand-ins only; these outcomes say nothing about the benchmark',controls_segments='real' if REALC else 'synthetic',candidate_sha256=cand,tests=[dict(name=n,passed=o) for n,o in Q],passed=sum(o for _,o in Q),total=len(Q),comparisons=sum(c['actual'] for k in(1,2) for s in STAGES if s!='controls' for c in json.load(open(seg_dir(camp,k,s)+'/results.json'))['cells'])),open(T+'/rehearsal.json','w'),indent=1)
print('RESULT','OK' if all(o for _,o in Q) else 'FAIL',sum(o for _,o in Q),'of',len(Q)); sys.exit(not all(o for _,o in Q))
