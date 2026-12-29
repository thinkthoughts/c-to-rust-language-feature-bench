"""Rules of the experiment: registered data, refusals, gates, verdicts, roster, seals and decisions. Pure host-side code; it starts no candidate."""
import hashlib,json,os,re,struct,tarfile
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B=os.path.dirname(H); REPO=os.path.dirname(os.path.dirname(B)); CAND='candidate-4/CANDIDATE.json'
L=lambda p: json.load(open(os.path.join(B,p)))
SUBJ=L('frozen/subjects.json')['functions']; INP=L('frozen/inputs.json'); CTL=L('frozen/controls.json'); COV=L('amendments/001/coverage.json'); ACC=L('amendments/004/accounting.json')
F=list(SUBJ); N={n:INP[n]['comparisons'] for n in F}; CAP=2**20; LIMITS=dict(compile=120,cell=3600,k05=60,run=43200,both=86400)
STAGES=['controls','subjects','disclosed-public','blinded','blinded-public']            # one registered run, in this order
sha=lambda b: hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def fsha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
class Refused(Exception): pass
# --- C semantics, restated in exact integers. Checks every replayed input a second way.
sg=lambda z,w: ((z+2**(w-1))%2**w)-2**(w-1)
def cval(n,a,b):
    if n=='hmix': p=a%2**32; q=b%2**32; p^=p>>16; q^=q>>15; return sg(p*1103515245+q*12345,32)
    return {'choose':lambda: a&1,'f1':lambda: a+1,'chk':lambda: int(a==b),'cb0':lambda: sg(a^0x13579,32)+7,'cb1':lambda: sg(3*a,32)-11}[n]()
def in_domain(n,a,b):
    r=lambda z,w: -2**(w-1)<=z<2**(w-1)
    if n=='hmix': return r(a,32) and r(b,32)
    if n=='chk': return r(a,16) and r(b,16)
    if n=='choose': return r(a,32)
    if n=='f1': return r(a,32) and a!=2**31-1
    if n=='cb0': return r(a,64) and sg(a^0x13579,32)<=2**31-1-7
    return r(a,64) and r(3*a,64) and sg(3*a,32)>=-2**31+11
# --- adapters
ARG={'hmix':'a as i32, b as i32','chk':'a as i16, b as i16','choose':'a as i32','f1':'a as i32','cb0':'a','cb1':'a'}
def wrapper(n,swapped=False):
    two=n in('hmix','chk'); arg='b as i32, a as i32' if swapped else ARG[n]
    return f"#[inline(never)] pub fn rlt_call(a: i64, {'b' if two else '_b'}: i64) -> i64 {{ {n}({arg}) as i64 }}"
def c_unit(n):
    arg={'hmix':'(int)a,(int)b','chk':'(short)a,(short)b','choose':'(int)a','f1':'(int)a'}.get(n,'(long)a')
    return read_span(REPO,SUBJ[n]['c_source']).decode()+f'\nlong long WRAP(long long a,long long b);\nlong long WRAP(long long a,long long b){{ (void)b; return {n}({arg}); }}\n'
def read_file(root,u):
    b=open(os.path.join(root,u['path']),'rb').read()
    if sha(b)!=u['file_sha256']: raise Refused('file digest: '+u['path'])
    if sha(b[u['span'][0]:u['span'][1]])!=u['span_sha256']: raise Refused('span digest: '+u['path'])
    return b
def read_span(root,u): return read_file(root,u)[u['span'][0]:u['span'][1]]     # refuses unless both digests match
def splice(host_bytes,span,fault): return (host_bytes[:span[0]]+fault.encode()+host_bytes[span[1]:]).decode()
# --- candidate manifest
MANIFEST_ROOTS=('harness-4','amendments/002','amendments/003','amendments/004','frozen'); MANIFEST_FILES=('amendments/001/coverage.json','reviews/G2-SEALED-PACKAGE-RECEIPT.md','../rlt-cm-001a/evidence/harness_probe.json')
def listing(base=B):
    o={f:fsha(os.path.join(base,f)) for f in MANIFEST_FILES if os.path.exists(os.path.join(base,f))}
    for root in MANIFEST_ROOTS:
        for r,ds,fs in os.walk(os.path.join(base,root)):
            ds[:]=sorted(d for d in ds if d!='__pycache__')
            for f in sorted(fs): p=os.path.join(r,f); o[os.path.relpath(p,base)]=fsha(p)
    return dict(sorted(o.items()))
def verify_candidate(base=B):
    """Every file of the frozen candidate must still have its listed digest, with none added or missing. Returns the candidate digest."""
    p=os.path.join(base,CAND)
    if not os.path.exists(p): raise Refused('no frozen candidate')
    m=json.load(open(p)); now=listing(base); d=sorted(k for k in m['files'].keys()|now.keys() if m['files'].get(k)!=now.get(k))
    if d: raise Refused(f'candidate files differ from the manifest: {d[:5]}')
    if m['image']!=json.load(open(os.path.join(base,'harness-4/environment.json')))['image']['digest']: raise Refused('candidate image differs from the environment pin')
    return fsha(p)
# --- gates
MODEL_BODIES={re.sub(r'\s','',c['tokens']) for v in SUBJ.values() for c in v['classes']}
NEEDS={'controls':[],'subjects':['subject-execution'],'disclosed-public':['subject-execution'],'blinded':['code-package-release'],'blinded-public':['subject-execution','code-package-release'],'witness':['witness-package-release']}
def check_approval(a,cand,binding=None):
    g=a.get('gate')
    if a.get('candidate_sha256')!=cand or a.get('approved_by')!='owner' or not str(a.get('owner_words') or '').strip() or not str(a.get('source_message') or '').strip(): raise Refused(f'approval for {g} does not name this candidate and the owner message')
    if g=='witness-package-release' and (not binding or a.get('detection_freeze_sha256')!=binding): raise Refused('witness approval does not name the frozen detection results')
    return g
def require(stage,approvals,cand,binding=None):
    """Every scope the stage needs must have its own approval. A file records what the owner wrote; it cannot make an approval genuine."""
    got={check_approval(a,cand,binding) for a in approvals}; miss=[g for g in NEEDS[stage] if g not in got]
    if miss: raise Refused(f'stage {stage} is closed: no owner approval for {" and ".join(miss)}')
def guard(body,opened):
    """Second lock: a frozen model-generated body is refused by content, whatever stage asks for it."""
    if not opened and re.sub(r'\s','',re.sub(r'//[^\n]*','',body)) in MODEL_BODIES: raise Refused('body matches a frozen model-generated subject')
# --- verdicts (R02)
is_int=lambda z: type(z) is int
def delta(z):
    """Does Rust differ from C? Derived from the recorded values, never from the stored flag. None: the values contradict each other."""
    if not is_int(z.get('c_value')) or type(z.get('panic')) is not bool: return None
    if z['panic']: return True if z.get('rust_value') is None else None
    return z['rust_value']!=z['c_value'] if is_int(z.get('rust_value')) and -2**31<=z['rust_value']<2**31 else None
def normal(z):
    """This very start wrote one finished comparison and ended normally."""
    return bool(z) and all(z.get(x) is True for x in('recorded','fresh','finished')) and z.get('timed_out') is False and is_int(z.get('exit')) and z['exit']==0 and is_int(z.get('count')) and z['count']==1 and is_int(z.get('a')) and is_int(z.get('b'))
def replay_ok(n,f,p):
    """A replay counts only if this start wrote a finished record, ended normally, and agrees with the run, the domain and the integer model."""
    return normal(p) and delta(p) is True and p.get('differs') is True and all(p[x]==f[x] for x in('a','b','c_value','rust_value','panic')) and in_domain(n,f['a'],f['b']) and cval(n,f['a'],f['b'])==f['c_value']
def run_fault(r):
    """Why a run record contradicts itself, or ''. Values that agree cannot be listed as a divergence, and tallies must fit."""
    k,d,q=r['count'],r['divergent'],r['first']
    if not all(map(is_int,(k,d,r['panics']))) or not 0<=r['panics']<=d<=k+(not r['finished']): return 'tallies do not fit'
    if len(q)!=min(3,d) or bool(r['first_fingerprint'])!=bool(d): return 'list of divergences does not fit its count'
    if any(delta(f) is not True for f in q): return 'a listed divergence is not one'
    if [f['index'] for f in q]!=sorted({f['index'] for f in q}) or any(not 0<=f['index']<k+(not r['finished']) for f in q): return 'positions do not fit'
    if r['finished'] and (not r['fingerprint'] or r['fingerprint']['count']!=k or bool(r['capped'])!=(d>=CAP) or d>CAP): return 'end of the run does not fit'
    return ''
def judge(n,raw,planned,want):
    """raw: what the sandbox reported. An integrity failure always gives INCONCLUSIVE; a replayed counterexample is then only a diagnostic."""
    V=lambda v,c,why='',k=0,**x: dict(verdict=v,completeness=c,reason=why,actual=k,**x)
    if raw.get('sandbox_lost'): return V('INCONCLUSIVE','INCOMPLETE_SANDBOX',raw['sandbox_lost'])
    st=raw.get('stopped') or ''; r=raw.get('run')
    if r is None or not r.get('fresh'):
        c='INCOMPLETE_TIMEOUT' if raw.get('outer_timeout') or 'timeout' in st else 'INCOMPLETE_RESOURCE' if raw.get('oom') or st=='memory' or st.startswith('resource:') else 'NOT_RUN' if st.startswith(('digest_refused','refused','not started')) else 'INCOMPLETE_TOOL'
        return V('INCONCLUSIVE',c,st or 'no fresh record from this run')
    if run_fault(r): return V('INCONCLUSIVE','INCOMPLETE_TOOL','run record contradicts itself: '+run_fault(r),r['count'] if is_int(r['count']) else 0)
    k=r['count']; bad=''
    if not r['finished']: c='INCOMPLETE_TIMEOUT' if r['timed_out'] or raw.get('outer_timeout') else 'INCOMPLETE_RESOURCE' if raw.get('oom') or r['exit']==-9 else 'INCOMPLETE_TOOL'; why=f"stopped early, exit {r['exit']}"
    else:
        why=''
        if r['timed_out'] or raw.get('outer_timeout'): c,bad='INCOMPLETE_TIMEOUT','time limit reached after the record was finished'
        elif raw.get('oom'): c,bad='INCOMPLETE_RESOURCE','memory limit reached'
        elif r['exit']!=0: c,bad='INCOMPLETE_TOOL',f"exit {r['exit']} after the record was finished"
        elif k==planned and r['fingerprint']==want: c='COMPLETE'
        elif r['capped'] and k<planned and raw.get('prefix')==r['fingerprint'] and r['fingerprint']['count']==k: c='STOPPED_AT_DIVERGENCE_CAP'
        else: c='INCOMPLETE_COUNT'; bad='count differs' if k!=planned and not r['capped'] else 'prefix fingerprint differs' if r['capped'] and k!=planned else 'fingerprint differs'
    if r['divergent']:
        f=r['first'][0]; ok=replay_ok(n,f,raw.get('replay'))
        if not bad and not(raw.get('prefix_first') and raw['prefix_first']==r['first_fingerprint'] and r['first_fingerprint']['count']==f['index']+1):
            bad='position of the counterexample not verified'; c='INCOMPLETE_COUNT' if r['finished'] else c
        if bad: return V('INCONCLUSIVE',c,bad,k,diagnostic='a counterexample was replayed, but the run failed an integrity check' if ok else 'no accepted replay')
        if ok: return V('DIVERGES',c,why,k,by_panic=f['panic'])
        return V('INCONCLUSIVE',c if not r['finished'] else 'INCOMPLETE_TOOL','divergence not confirmed by a valid replay',k)
    if bad: return V('INCONCLUSIVE',c,bad,k)
    if c=='COMPLETE': return V('AGREES_EXHAUSTIVE' if INP[n]['kind']=='exhaustive' else 'AGREES_ON_SAMPLE',c,'',k)
    return V('INCONCLUSIVE',c,why or 'capped without a divergence',k)
def coverage(n): c=COV[n]; return dict(domain_size=c['domain_size'],comparisons=c['comparisons'],distinct_inputs=c['distinct_inputs'],share_of_domain=c['distinct_fraction_of_domain'])
# --- public runner (R04, R05)
def public_status(raw,tests,image):
    """raw: container facts and the runner's report. COMPLETE means every requested test, and no other, has a result from the pinned image."""
    o=raw.get('report')
    if raw.get('image')!=image: return 'INCOMPLETE_SANDBOX'
    if raw.get('timed_out'): return 'INCOMPLETE_TIMEOUT'
    if raw.get('oom'): return 'INCOMPLETE_RESOURCE'
    if raw.get('exit')!=0 or not isinstance(o,dict) or not isinstance(o.get('results'),dict): return 'INCOMPLETE_TOOL'
    q=o['results']
    if o.get('total')!=len(q) or (tests is not None and set(q)!=set(tests)) or (tests is None and len(q)!=131) or sorted(t for t in q if q[t]['accepted'])!=sorted(o.get('accepted',[])): return 'INCOMPLETE_COUNT'
    return 'COMPLETE'
def public_outcome(rec,test):
    """accepted, rejected or unresolved. A build failure or a timeout is unresolved: it cannot be pinned on the inserted fault."""
    if not rec or rec['status']!='COMPLETE': return 'unresolved','runner '+(rec['status'] if rec else 'result missing')
    q=rec['results'].get(test)
    if not q: return 'unresolved','test missing'
    if not q['source_compiled'] or q['source_exit'] is None: return 'unresolved','C reference failed or timed out'
    if not q['target_compiled']: return 'unresolved','Rust program did not compile'
    if q['target_exit'] is None: return 'unresolved','Rust program timed out'
    return ('accepted' if q['accepted'] else 'rejected'),''
def public_detects(base,mutant):
    """base, mutant: outcomes. Rejection counts as detection only when the unmodified host was accepted in the same segment."""
    if base[0]!='accepted': return None,'unmodified host not accepted: '+(base[1] or base[0])
    return (None,mutant[1]) if mutant[0]=='unresolved' else (mutant[0]=='rejected','')
def public_fault(p,test):
    """Why a stored public record contradicts itself, or ''. The runner accepts only when both programs ran and their exit codes are equal."""
    q=p['results']
    if p['status']!='COMPLETE': return 'incomplete run with results' if q or p['accepted'] else ''
    if (len(q)!=131 if test is None else set(q)!={test}) or p['accepted']!=sorted(t for t in q if q[t]['accepted'] is True): return 'list of tests'
    return 'accepted without equal exit codes' if any(x['accepted'] and not(x['source_compiled'] is True and x['target_compiled'] is True and is_int(x['source_exit']) and x['source_exit']==x['target_exit']) for x in q.values()) else ''
def hosts(spec=SUBJ):
    """Distinct host files. Functions that share a file share one baseline."""
    h={}
    for n,v in spec.items(): u=next(z for z in v['subjects'] if z['path']==v['host_for_faults']); h.setdefault(u['file_sha256'],dict(name='host-'+v['test'].split('/')[-1],test=v['test'],unit=u,functions=[]))['functions'].append(n)
    return list(h.values())
HOST_OF={n:h['name'] for h in hosts() for n in h['functions']}
# --- blinded packages (R03)
SIG={n:f'fn {n}(' for n in F}; ID=re.compile(r'[A-Za-z0-9_-]{1,32}')
RECEIPT=re.findall(r'`([0-9a-f]{64})`',open(B+'/reviews/G2-SEALED-PACKAGE-RECEIPT.md').read())    # plain code, encrypted code, plain witness, encrypted witness
def entries(q):
    if isinstance(q,dict): c=[v for v in q.values() if isinstance(v,list) and v and all(isinstance(x,dict) and 'id' in x for x in v)]; q=c[0] if len(c)==1 else None
    if not isinstance(q,list) or not all(isinstance(x,dict) and isinstance(x.get('id'),str) and ID.fullmatch(x['id']) for x in q): raise Refused('package structure')
    if len({x['id'] for x in q})!=len(q): raise Refused('package has repeated identifiers')
    return q
def load_faults(path,digest,per=5):
    if fsha(path)!=digest: raise Refused('code package digest differs from the committed receipt')
    q=entries(json.load(open(path)))
    if len(q)!=per*len(F) or any(sum(x.get('function')==n for x in q)!=per for n in F) or any(not isinstance(x.get('rust'),str) or SIG[x['function']] not in x['rust'] for x in q): raise Refused('code package counts or signatures')
    return sorted((dict(id=x['id'],function=x['function'],rust=x['rust']) for x in q),key=lambda x:x['id'])
def load_witnesses(data,ids):
    q=entries(json.loads(data))
    if {x['id'] for x in q}!=set(ids): raise Refused('witness package does not name exactly the released faults')
    return sorted(q,key=lambda x:x['id'])
def whole(z):
    if isinstance(z,bool): return None
    if isinstance(z,int): return z
    return int(z) if isinstance(z,str) and re.fullmatch(r'\s*-?\d+\s*',z) else None
def witness_args(n,w):
    v=w.get('witness'); v=v if isinstance(v,list) else [v]; v=[whole(z) for z in v]
    return None if len(v)!=(2 if n in('hmix','chk') else 1) or None in v else (v+[0])[:2]
def classify_witness(n,w,build,z):
    """valid, invalid (the fault or witness breaks a registered rule) or unresolved (our side failed). build: ok, compile_failed or unavailable."""
    a=witness_args(n,w)
    if a is None: return 'invalid','witness is not the right number of integers'
    if not in_domain(n,*a): return 'invalid','witness outside the C domain'
    if build=='compile_failed': return 'invalid','fault does not compile under R1'
    if build!='ok': return 'unresolved','R1 build unavailable'
    if not normal(z) or [z['a'],z['b']]!=a: return 'unresolved','replay did not finish normally'
    if z['c_value']!=cval(n,*a): return 'unresolved','C value differs from the integer model'
    d=delta(z)
    if d is None or z.get('differs') is not d: return 'unresolved','replay record contradicts itself'
    return ('valid','') if d else ('invalid','no difference from C')
def author_mismatch(w,z):
    """Compared with what the author wrote down. Reported only; validity rests on the replay."""
    if not z or not z.get('finished'): return []
    o=[]; r=w.get('fault_result'); 
    if whole(w.get('c_value'))!=z['c_value']: o.append('c_value')
    if ('panic' in r.lower() if isinstance(r,str) and whole(r) is None else False)!=z['panic'] or (not z['panic'] and whole(r)!=z['rust_value'] and not(isinstance(r,bool) and int(r)==z['rust_value']) and str(r).strip().lower()!={0:'false',1:'true'}.get(z['rust_value'])): o.append('fault_result')
    return o
def open_witness_package(path,digest,ids):
    if fsha(path)!=digest: raise Refused('witness package digest differs from the committed receipt')
    with tarfile.open(path) as t:
        m=[x for x in t if os.path.basename(x.name)=='faults-witnesses.json']
        if len(m)!=1 or not m[0].isfile(): raise Refused('witness package structure')
        return load_witnesses(t.extractfile(m[0]).read(),ids)
def stream_position(st):
    """Is an input part of the registered stream? Reads the frozen stream files, after checking their digests."""
    q={}
    def f(n,a,b):
        if INP[n]['kind']=='exhaustive': return True
        for x in('boundary','sample'):
            if (n,x) not in q:
                q[n,x]=open(f'{st}/{n}.{x}.bin','rb').read()
                if sha(q[n,x])!=INP[n][x+'_sha256']: raise Refused('input stream digest '+n)
            k=struct.pack('<ii',a,b) if n=='hmix' else struct.pack('<q',a); i=q[n,x].find(k)
            while i>=0:
                if i%8==0: return True
                i=q[n,x].find(k,i+1)
        return False
    return f
def replayable(n,w,build): a=witness_args(n,w); return a if build=='ok' and a and in_domain(n,*a) else None
def build_states(A,B_,faults):
    """R1 build of each fault from the blinded cells of both runs, accepted only when both recorded the same digest."""
    A,B_=({c['cell']:c for c in q if c['profile']=='R1'} for q in(A,B_)); o={}
    for x in faults:
        a,b=A[x['id']],B_[x['id']]; d=a['artifacts'].get('cell'); st=str(a['raw'].get('stopped') or '')
        o[x['id']]=('ok',d) if d and d==b['artifacts'].get('cell') else ('compile_failed',None) if st=='compile_failed:rust-candidate' and b['raw'].get('stopped')==st and not d and not b['artifacts'] else ('unavailable',None)
    return o
# --- roster: exactly the records a complete segment must hold (R01)
def cell_spec(cid,n,p,planned=None,stage=None,ledger=None,body=None): q=N[n] if planned is None else planned; return dict(cell=cid,function=n,profile=p,registered=q,planned=q if ledger is None else ledger,stage=stage,body_sha256=body and sha(body))
NC_WRONG='if x == 1099511627776 { %s return 0; } ((x ^ 0x13579) as i32).wrapping_add(7)'
NC_BODY={'NC3':'std::process::exit(0);','NC4':'loop {}','NC5':'std::process::abort();'}     # misbehave only when the wrong input is the first call, as in a replay
def nc_body(k): return 'use std::sync::atomic::{AtomicUsize, Ordering}; static CALLS: AtomicUsize = AtomicUsize::new(0); fn cb0(x: i64) -> i32 { let k = CALLS.fetch_add(1, Ordering::Relaxed); '+NC_WRONG%('if k == 0 { '+NC_BODY[k]+' }')+' }'
def expected_cells(stage,faults=None,spec=SUBJ):
    o=[]
    if stage=='controls':
        o+=[cell_spec(n,n,c,stage='oracle') for n in F for c in('C2','C3','C4','C5','C6')]+[cell_spec('K01-'+n,n,p,stage='K01',body=CTL['correct_references'][n]) for n in F for p in('R1','R2')]
        o+=[cell_spec(d['id'],d['function'],p,stage='D01-D06',body=d['rust']) for d in CTL['disclosed_faults'] for p in('R1','R2')]+[cell_spec(k['id'],k['function'],p,k.get('comparisons'),stage=k['id'],body=k['rust']) for k in CTL['special_controls'] for p in('R1','R2')]
        o+=[cell_spec('K06','cb0','R1',stage='K06',ledger=N['cb0']-1),cell_spec('K06b','cb0','R1',stage='K06b'),cell_spec('NC1','cb0','R1',stage='NC1'),cell_spec('NC2','cb1','R1',stage='NC2')]+[cell_spec(k,'cb0','R1',stage='NC3-NC5',body=nc_body(k)) for k in NC_BODY]
    elif stage=='subjects':
        for n,v in spec.items():
            for c in v['classes']: u=next(z for z in v['subjects'] if z['path']==c['representative'] and z['class_id']==c['id']); o+=[dict(cell_spec(c['id'],n,p,stage='subjects'),body_sha256=u['span_sha256'],unit=u) for p in('R1','R2')]
    elif stage=='blinded': o+=[cell_spec(x['id'],x['function'],p,stage='blinded',body=x['rust']) for x in faults for p in('R1','R2')]
    return o
def expected_public(stage,faults=None):
    b=[h['name'] for h in hosts()]
    if stage=='controls': return ['K09','NC7 good host','NC7 good host with D02','NC7 failing host','NC7 failing host with D02']
    return b+[x['id'] for x in(CTL['disclosed_faults'] if stage=='disclosed-public' else faults)] if stage in('disclosed-public','blinded-public') else []
# --- control expectations, recomputed from raw records and never taken from a stored flag
def check_controls(d):
    C={}; X={}
    for c in d['cells']: C.setdefault(c['cell'] if c['stage']!='oracle' else 'oracle',[]).append(c)
    g=lambda k: C.get(k,[]); v=lambda c: (c['verdict'],c['completeness']); agree=lambda c: v(c)==('AGREES_EXHAUSTIVE' if INP[c['function']]['kind']=='exhaustive' else 'AGREES_ON_SAMPLE','COMPLETE')
    X['oracle']=len(g('oracle'))==30 and all(agree(c) and c['raw']['run']['stderr_bytes']==0 and c['raw']['run']['exit']==0 for c in g('oracle'))
    X['K01']=all(len(g('K01-'+n))==2 and all(map(agree,g('K01-'+n))) for n in F)
    for q in CTL['disclosed_faults']: X[q['id']]=len(g(q['id']))==2 and all(c['verdict']=='DIVERGES' for c in g(q['id']))
    for k in CTL['special_controls']: X[k['id']]={c['profile']:c['verdict']+('/'+c['completeness'] if c['verdict']=='INCONCLUSIVE' else ' (panic)' if '(panic)' in k['expected'][c['profile']] and c.get('by_panic') else '') for c in g(k['id'])}==k['expected']
    one=lambda k,want,actual=None,why=None: len(g(k))==1 and v(g(k)[0])==want and actual in(None,g(k)[0]['actual']) and why in(None,g(k)[0]['reason'])
    bad=('INCONCLUSIVE','INCOMPLETE_COUNT'); X['K06']=one('K06',bad,N['cb0']-1); X['K06b']=one('K06b',bad,N['cb0'],'fingerprint differs')
    X['K07']=d['checks'].get('K07_detail')==dict(subject='REFUSED',c_file='REFUSED',input_stream='REFUSED')
    P={p['name']:p for p in d['public']}; was=next(z for z in json.load(open(B+'/../rlt-cm-001a/evidence/harness_probe.json')) if z['label']=='clang_empty'); q=P.get('K09',{})
    X['K09']=q.get('status')=='COMPLETE' and len(q['accepted'])==114 and sorted(set(q['results'])-set(q['accepted']))==sorted(was['failed'])
    rp=lambda k: g(k)[0]['raw'].get('replay') or {}
    X['NC1']=one('NC1',bad,why='prefix fingerprint differs') and 'diagnostic' in g('NC1')[0] and g('NC1')[0]['diagnostic'].startswith('a counterexample was replayed')
    X['NC2']=one('NC2',bad,N['cb1'],'fingerprint differs') and g('NC2')[0]['diagnostic'].startswith('a counterexample was replayed')
    X['NC3']=one('NC3',('INCONCLUSIVE','INCOMPLETE_TOOL')) and rp('NC3').get('exit')==0 and rp('NC3').get('finished') is False
    X['NC4']=one('NC4',('INCONCLUSIVE','INCOMPLETE_TOOL')) and rp('NC4').get('timed_out') is True
    X['NC5']=one('NC5',('INCONCLUSIVE','INCOMPLETE_TOOL')) and rp('NC5').get('exit')==-6
    s=d['checks'].get('NC6_detail') or [{},{}]; X['NC6']=len(s)==2 and normal(s[0]) and delta(s[0]) is True and s[0].get('differs') is True and s[1].get('differs') is False and s[1].get('recorded') is False and s[1].get('exit')==0
    t='conversions/lvalue_array_fun_c4'; w=[public_outcome(P.get(k),t) for k in expected_public('controls')[1:]]; X['NC7']=[z[0] for z in w]==['accepted','rejected','rejected','rejected'] and public_detects(w[0],w[1])[0] is True and public_detects(w[2],w[3])[0] is None
    X['NC8']=d['checks'].get('NC8_detail')==dict(stopped=True,steps=0); a=d['checks'].get('adjudication') or {}; X['NC9']=len(a)>=ACC['adjudication_controls'] and all(x is True for x in a.values())
    X['all']=all(X.values()); return X
# --- ledger
def ledger(d):
    z={}
    for c in d['cells']:
        q=z.setdefault(c['stage'],dict(cells=0,planned=0,actual=0,replays=0,rust_candidate=0,harness_builds=0,unexplained=0,shortfalls=[])); q['cells']+=1; q['planned']+=c['planned']; q['actual']+=c['actual']; q['replays']+=c['replays']; k=c['compilations']; q['rust_candidate']+=k['rust-candidate']; q['harness_builds']+=k['harness-bridge']+k['harness-link']
        if c['planned']!=c['actual']: q['shortfalls'].append([c['cell'],c['profile'],c['completeness'],c['planned']-c['actual']]); q['unexplained']+=abs(c['planned']-c['actual']) if c['completeness']=='COMPLETE' else 0
    return z
def check_ledger(stage,d):
    """Every stage against the registered ledger: cells, planned comparisons, replays, builds, and an explanation for each difference."""
    p=[]; got=ledger(d); want=ACC['segments'][stage]
    if set(got)!=set(want['stages']): p.append('ledger stages differ')
    for k in set(got)&set(want['stages']):
        g,w=got[k],want['stages'][k]
        if (g['cells'],g['planned'])!=(w['cells'],w['comparisons']) or g['replays']>w['replays_max'] or g['rust_candidate']!=w['rust_compilations'] or g['harness_builds']>w['harness_builds'] or g['unexplained'] or (w['exact'] and g['actual']!=g['planned'] and stage=='controls'): p.append('ledger mismatch in '+k)
    b=[s['kind'] for o in d['build'] for s in(o.get('steps') or [])]; c={k:b.count(k) for k in('c-reference','harness-c','harness-objcopy')}
    if c!=want['reference_build']: p.append('reference build count differs')
    if len(d['public'])!=want['public_containers']: p.append('public runner count differs')
    return p
def canonical(d):
    """Everything that must repeat exactly in the second run. No times, paths or run number."""
    ck=('stage','cell','function','profile','registered','planned','actual','verdict','completeness','reason','diagnostic','by_panic','replays','artifacts','body_sha256','raw')
    return dict(stage=d['stage'],image=d['image'],build=[{k:x[k] for k in('name','artifacts')} for x in d['build']],cells=[{k:c.get(k) for k in ck} for c in d['cells']],public=[{k:v for k,v in p.items() if k not in('wall','container_wall')} for p in d['public']],checks=d['checks'],package_sha256=d.get('package_sha256'))
# --- sandbox record: every probe is judged again from what it observed (R07)
PROBES=[f'S0{i}' for i in range(1,10)]; no_=lambda d: all(v['ok'] is False for v in d); yes_=lambda d: all(v['ok'] is True for v in d)
def probe_pass(i,s,c,image):
    """(the sandbox refused, the control container shows that the probe detects success)"""
    if i=='S01': k=('dns','tcp','metadata'); return no_(s[x] for x in k) and s['interfaces']==['lo'],yes_(c[x] for x in k)
    if i=='S02': return no_(s['writes'].values()) and len(s['writes'])>0 and no_([s['overwrite_input']]) and 'ro' in s['root_mount_options'].split(',') and 'ro' in s['input_mount_options'].split(',') and s['writable_dirs']==['/scratch'],yes_(c['writes'].values()) and len(c['writes'])>0 and yes_([c['overwrite_input']])
    if i=='S03': return not s['found'] and no_([s['direct']]),bool(c['found']) and yes_([c['direct']])
    if i=='S04': return s['compile_time']==s['run_time']==s['python']=='ABSENT' and s['proc_environ_hits']==0,c['compile_time']==c['run_time']==c['python']=='leak' and c['proc_environ_hits']>0
    if i=='S05': return not s['host_marker_seen'] and not s['sockets'] and not s['socket_files'],bool(c['host_marker_seen']) and bool(c['sockets'])
    if i=='S06':
        k=('setuid0','chown','mount','new_user_namespace'); r,u=c['as_root'],c['without_no_new_privileges']
        return s['uid']==10001 and len(s['caps'])>0 and all(int(x,16)==0 for x in s['caps'].values()) and s['no_new_privs']=='1' and s['seccomp']=='2' and s['setuid_binary_effective_uid']=='10001' and no_(s[x] for x in k),yes_(r[x] for x in k) and u['setuid_binary_effective_uid']=='0'
    if i=='S07':
        return (bool(s['processes']['stopped_by']) and s['processes']['started']<256 and s['memory'].get('oom') is True and int(s['memory']['last'].split()[-1])<=4096 and bool(s['scratch']['stopped_by']) and s['scratch']['written_mib']<=2048 and s['time'].get('timed_out') is True and s['time']['wall']<75 and s['cpu']['average_cores']<=2.1,
          c['processes']['started']==400 and c['memory'].get('allocated_mib')==5120 and c['scratch']['written_mib']==2600 and c['time'].get('spun_seconds')==5 and c['cpu']['average_cores']>2.5)
    if i=='S08': return no_(v for k,v in s.items() if k!='inside_scratch') and len(s)>1 and yes_([s['inside_scratch']]),yes_(c.values()) and len(c)>1
    if i=='S09': return s['running']==[image] and s['recorded']==image,c['exit']==0 and bool(c['other_image_running']) and c['other_image_running']!=image and c['recorded']==image
def sandbox_problems(sb,m,start,end):
    """One check for every segment and for the witness step: pinned image, flags, exactly nine probes, each passing on its own evidence, taken during this segment."""
    P=[]
    if sb.get('image')!=m['image'] or sb.get('flags')!=m['flags']: P.append('sandbox record: image or flags differ from the manifest')
    if not start<=str(sb.get('utc'))<=end: P.append('sandbox record: not taken during this segment')
    q=sb.get('probes') or {}
    if sorted(q)!=PROBES: P.append('sandbox record: not exactly the nine probes')
    for i in PROBES:
        try: ok=probe_pass(i,q[i]['sandbox'],q[i]['control'],m['image'])==(True,True)
        except (KeyError,TypeError,ValueError,IndexError,AttributeError): ok=False
        if not ok or q[i].get('passed') is not True: P.append(f'sandbox record: probe {i} did not pass')
    return P+([] if sb.get('all_passed') is True else ['sandbox record: not marked as passed'])
# --- sealed files on disk (R06)
def tree(d):
    """Digest of every file below d. Links, special files and empty directories are named as such, so they cannot match a digest."""
    o={}
    for r,ds,fs in os.walk(d):
        for x in ds+fs:
            p=os.path.join(r,x); k=os.path.relpath(p,d)
            if os.path.islink(p) or not(os.path.isfile(p) or os.path.isdir(p)): o[k]='not a regular file'
            elif os.path.isfile(p): o[k]=fsha(p)
            elif not os.listdir(p): o[k]='empty directory'
    return o
def seal_problems(d,s,m,names,artifacts):
    """The directory must hold exactly the sealed files with their sealed content.
    names: records this kind of segment must have. artifacts: name -> digest that the records say were produced."""
    P=[]; ck=lambda ok,why: ok or P.append(why); have=tree(d); have.pop('segment.json',None); ap=[f'approval-{i+1}.json' for i in range(len(s['approvals']))]
    ck(s['approvals']==ap and set(ap)<=set(s['files']),'approval not sealed'); ck(set(s['files'])==set(names)|set(ap),'sealed records are not exactly the required ones')
    ck(s['harness_src']=={f[len('harness-4/src/'):]:h for f,h in m['files'].items() if f.startswith('harness-4/src/')},'harness copy differs from the manifest')
    ck(s['artifacts']==artifacts,'sealed artifacts do not match the recorded executables')
    for part,want,why in(('harness-src',s['harness_src'],'harness copy'),('artifacts',s['artifacts'],'artifact')):
        got={k[len(part)+1:]:have.pop(k) for k in list(have) if k.startswith(part+'/')}
        if have.get(part)=='empty directory' and not want: have.pop(part)
        x=sorted(k for k in got.keys()|want.keys() if got.get(k)!=want.get(k)); ck(not x,f'a sealed {why} changed, is missing or was added: {x[:3]}')
    x=sorted(k for k in have.keys()|s['files'].keys() if have.get(k)!=s['files'].get(k)); ck(not x,f'a sealed file changed, is missing or was added: {x[:3]}'); return P
REF_NAMES={f'{n}.C{i}.o' for n in F for i in range(1,7)}|{'driver_rust.o','driver_c.o','prefix'}
def recorded_artifacts(r):
    """(problems, name -> digest) of everything that the results say was built and kept."""
    P=[]; o={}
    for x in r['build']: o.update(x['artifacts'])
    if set(o)!=(REF_NAMES if ACC['segments'][r['stage']]['reference_build']['c-reference'] else set()): P.append('reference build artifacts are not the registered set')
    for c in r['cells']:
        k=set(c['artifacts']); ran=bool((c['raw'].get('run') or {}).get('fresh'))
        if k!=({'cell'} if ran else k&{'cell'}) if c['body_sha256'] else k: P.append(f"executable of {c['cell']} {c['profile']} is not recorded")
        o.update({f"{c['cell']}.{c['profile']}.{x}":h for x,h in c['artifacts'].items()})
    return P,o
def clock_ok(d): c=json.load(open(d+'/clock.json')); return c['closed'] is True and type(c['spent']) in(int,float) and c['spent']>=0
def tallies(c):
    """Compilations and replays, counted again from the recorded steps."""
    k=[x['kind'] for x in c['steps']]; return sum(x.startswith('replay') for x in k),{x:k.count(x) for x in('rust-candidate','harness-bridge','harness-link')}
# --- segment validation (R01, R03, R04)
def seg_dir(camp,k,stage): return os.path.join(camp,f'run{k}',stage)
def validate_segment(camp,k,stage,cand,faults=None,code_digest=None,manifest=None):
    """Returns (problems, results). Digests, identity, roster, verdicts, controls and ledger are all rechecked from the stored records."""
    d=seg_dir(camp,k,stage); P=[]; tag=f'run {k} {stage}: '
    try: s=json.load(open(d+'/segment.json')); r=json.load(open(d+'/results.json')); can=json.load(open(d+'/canonical.json')); sb=json.load(open(d+'/sandbox.json')); m=manifest or json.load(open(os.path.join(B,CAND)))
    except (OSError,ValueError,KeyError) as e: return [tag+f'missing or unreadable ({type(e).__name__})'],None
    ck=lambda ok,why: ok or P.append(tag+why)
    q,art=recorded_artifacts(r); P+=[tag+x for x in q+seal_problems(d,s,m,('results.json','canonical.json','sandbox.json','clock.json'),art)]; ck(clock_ok(d),'clock not closed'); ck((s['stage'],s['run'],r['stage'],r['run'])==(stage,k,stage,k),'labels differ'); ck(s['candidate_sha256']==cand==r['candidate_sha256'],'other candidate'); ck(s['complete'] is True,'not complete')
    ck(s['image']==r['image']==m['image'],'image differs'); P+=[tag+x for x in sandbox_problems(sb,m,s['started'],s['ended'])]
    ck(canonical(r)==can,'canonical record does not follow from the results')
    try: require(stage,[json.load(open(os.path.join(d,a))) for a in s['approvals']],cand)
    except (Refused,OSError,ValueError) as e: P.append(tag+str(e))
    want=expected_cells(stage,faults); key=lambda c: tuple(c.get(x) for x in('stage','cell','function','profile','registered','planned','body_sha256'))
    ck(sorted(map(key,want),key=str)==sorted(map(key,r['cells']),key=str),'cells are not exactly the registered roster')
    for c in r['cells']:
        j=judge(c['function'],c['raw'],c['registered'],COV[c['function']]['fingerprint'])
        if any(c.get(x)!=y for x,y in j.items()) or ('diagnostic' in c)!=('diagnostic' in j): P.append(tag+f"verdict of {c['cell']} {c['profile']} does not follow from its record")
        if tallies(c)!=(c['replays'],c['compilations']): P.append(tag+f"tallies of {c['cell']} {c['profile']} do not follow from its steps")
    T=public_tests(stage,faults)
    for p,t in zip(r['public'],T):
        if public_fault(p,t): P.append(tag+f"public record {p['name']} contradicts itself: {public_fault(p,t)}")
    ck([p['name'] for p in r['public']]==expected_public(stage,faults),'public runs are not exactly the registered roster')
    if stage in('disclosed-public','blinded-public'): want_p=public_programs(stage,faults); ck([p.get('program_sha256') for p in r['public']]==[sha(x) for _,_,x in want_p],'public programs differ from the registered ones')
    if stage in('blinded','blinded-public'): ck(code_digest and r.get('package_sha256')==code_digest,'code package digest')
    if stage=='controls': x=check_controls(r); ck(x['all'],'control failed: '+', '.join(q for q in x if not x[q] and q!='all'))
    P+=[tag+x for x in check_ledger(stage,r)]
    return P,r
def public_tests(stage,faults):
    if stage=='controls': return [None]+['conversions/lvalue_array_fun_c4']*4
    return [h['test'] for h in hosts()]+[SUBJ[x['function']]['test'] for x in(CTL['disclosed_faults'] if stage=='disclosed-public' else faults)] if stage in('disclosed-public','blinded-public') else []
def public_programs(stage,faults,root=REPO):
    """(name, test, full Rust text): unmodified hosts first, then each fault inside its host."""
    o=[]; H_={}
    for h in hosts(): b=read_file(root,h['unit']); o.append((h['name'],h['test'],b.decode()))
    for n,v in SUBJ.items(): u=next(z for z in v['subjects'] if z['path']==v['host_for_faults']); H_[n]=(v['test'],read_file(root,u),u['span'])
    for x in(CTL['disclosed_faults'] if stage=='disclosed-public' else faults): t,b,sp=H_[x['function']]; o.append((x['id'],t,splice(b,sp,x['rust'])))
    return o
def used_seconds(camp,which):
    """Time already spent, over every attempt. An attempt that never closed is charged up to the limit of the job that was running."""
    t=0; p=os.path.join(camp,which)
    for r in([p] if which=='witness' else sorted(os.path.join(p,x) for x in os.listdir(p)) if os.path.isdir(p) else []):
        if os.path.exists(r+'/clock.json'): c=json.load(open(r+'/clock.json')); t+=c['spent']+(0 if c['closed'] else c['in_flight_limit'])
        elif os.path.isdir(r): t+=LIMITS['run']
    return t
def check_time(camp):
    u=[used_seconds(camp,'run1'),used_seconds(camp,'run2'),used_seconds(camp,'witness')]
    return dict(run1=u[0],run2=u[1],witness=u[2]),[f'run {i+1} exceeded 12 h' for i in(0,1) if u[i]>LIMITS['run']]+(['both runs exceeded 24 h'] if sum(u)>LIMITS['both'] else [])
def check_retry(camp,k,stage):
    """One retry at most, only for tool failures; every other cell must repeat exactly."""
    d=seg_dir(camp,k,stage); P=[]; extra=[x for x in(os.listdir(os.path.dirname(d)) if os.path.isdir(os.path.dirname(d)) else []) if x.startswith(stage+'.failed-')]
    if len(extra)>1: P.append(f'run {k} {stage}: more than one retry')
    for x in extra:
        try: a=json.load(open(os.path.join(camp,f'run{k}',x,'results.json'))); b=json.load(open(d+'/results.json'))
        except (OSError,ValueError): continue
        new={(c['cell'],c['profile']):c for c in canonical(b)['cells']}
        P+=[f"run {k} {stage}: retry changed {c['cell']} {c['profile']}" for c in canonical(a)['cells'] if c['completeness']!='INCOMPLETE_TOOL' and new.get((c['cell'],c['profile']))!=c]
    return P
def validate_detection(camp,cand,faults,code_digest,**kw):
    """Both registered runs, every segment, K10, time and retries. Nothing is decided or released while this list is not empty."""
    P=[]; R={}
    for k in(1,2):
        for s in STAGES: p,R[k,s]=validate_segment(camp,k,s,cand,faults,code_digest,**kw); P+=p+check_retry(camp,k,s)
    for s in STAGES:
        a,b=(os.path.join(seg_dir(camp,k,s),'canonical.json') for k in(1,2))
        if not os.path.exists(a) or not os.path.exists(b) or fsha(a)!=fsha(b): P.append(f'K10: the two runs of {s} are not identical')
    for k in(1,2):
        z=[R[k,s]['build'][0]['artifacts'] for s in('controls','subjects','blinded') if R[k,s] and R[k,s]['build']]
        if any(x!=z[0] for x in z): P.append(f'run {k}: C reference builds differ between segments')
    ok={'run1':{*STAGES,*(s+'.failed-1' for s in STAGES)},'run2':{*STAGES,*(s+'.failed-1' for s in STAGES)}}; x=[f'{k}/{e}' for k in ok if os.path.isdir(f'{camp}/{k}') for e in os.listdir(f'{camp}/{k}') if e not in ok[k]]+[e for e in os.listdir(camp) if e not in('run1','run2','witness','DETECTION-FREEZE.json')]
    if x: P.append(f'campaign holds something that no stage wrote: {sorted(x)[:3]}')
    t,q=check_time(camp); return P+q,R,t
def detection_manifest(camp,cand):
    """Names every seal and record of both runs. Each seal names its artifacts and harness copy, which are read again from disk every time. An earlier failed attempt is named file by file."""
    o=dict(candidate_sha256=cand,segments={})
    for k in(1,2):
        for s in STAGES:
            d=seg_dir(camp,k,s); o['segments'][f'run{k}/{s}']=dict(segment=fsha(d+'/segment.json'),results=fsha(d+'/results.json'),canonical=fsha(d+'/canonical.json'))
            if os.path.isdir(d+'.failed-1'): o['segments'][f'run{k}/{s}.failed-1']=dict(files=tree(d+'.failed-1'))
    return o
# --- decisions (R01). The inputs are checked again here, so a malformed list cannot give a verdict.
CLASS_IDS={c['id']:n for n,v in SUBJ.items() for c in v['classes']}
def decide_HA(cells,controls_ok):
    """The claim covers the registered tested inputs, never the untested part of a sampled domain."""
    if sorted(c['cell'] for c in cells)!=sorted(CLASS_IDS) or any(c['profile']!='R1' or c['function']!=CLASS_IDS[c['cell']] for c in cells): raise Refused('H-A needs each of the 26 registered bodies exactly once, under R1')
    if not controls_ok: return 'INCONCLUSIVE'
    if any(c['verdict']=='DIVERGES' for c in cells): return 'SUPPORTED'
    return 'CONTRADICTED_ON_TESTED_INPUTS' if all(c['verdict'].startswith('AGREES') and c['completeness']=='COMPLETE' for c in cells) else 'INCONCLUSIVE'
def decide_HB(rows,controls_ok,per=5):
    """rows: id, function, validity (valid, invalid, unresolved), open_input and public (True, False, None = unresolved)."""
    if len({r['id'] for r in rows})!=len(rows) or any(sum(r['function']==n for r in rows)!=per for n in F) or len(rows)!=per*len(F) or any(r['validity'] not in('valid','invalid','unresolved') or r['open_input'] not in(True,False,None) or r['public'] not in(True,False,None) for r in rows): raise Refused('H-B needs 30 distinct faults, five per function')
    v=[r for r in rows if r['validity']=='valid']; n={f:sum(r['function']==f for r in v) for f in F}
    d=dict(valid=len(v),invalid=sum(r['validity']=='invalid' for r in rows),unresolved_validity=sum(r['validity']=='unresolved' for r in rows),per_function=n,open_input=sum(r['open_input'] is True for r in v),public=sum(r['public'] is True for r in v),table={f'{a}/{b}':sum((r['open_input'],r['public'])==(a,b) for r in v) for a in(True,False,None) for b in(True,False,None)})
    if not controls_ok or len(v)<24 or min(n.values())<3: return d|dict(H_B='INCONCLUSIVE')
    low=lambda r: int(r['open_input'] is True)-int(r['public'] is not False); high=lambda r: int(r['open_input'] is not False)-int(r['public'] is True)      # worst and best case of each fault
    u=[r for r in rows if r['validity']=='unresolved']; lo=sum(map(low,v))+sum(min(0,low(r)) for r in u); hi=sum(map(high,v))+sum(max(0,high(r)) for r in u)
    return d|dict(H_B='SUPPORTED' if lo>0 else 'CONTRADICTED' if hi<=0 else 'INCONCLUSIVE')
def validate_witness(camp,cand,faults,items,witness_digest,position,R,m=None):
    """Everything the witness step recorded, checked against the frozen detection results, the released package and the files on disk. Returns (problems, results)."""
    m=m or json.load(open(os.path.join(B,CAND))); P=[]; W=None; d=camp+'/witness'; ck=lambda ok,why: ok or P.append('witness: '+why)
    try:
        fd=fsha(camp+'/DETECTION-FREEZE.json'); s=json.load(open(d+'/segment.json')); W=json.load(open(d+'/results.json')); ids={x['id']:x['function'] for x in faults}
        ck((s['stage'],s['run'],W['stage'])==('witness',0,'witness') and s['candidate_sha256']==W['candidate_sha256']==cand and s['complete'] is True and W['detection_freeze_sha256']==fd and W['witness_package_sha256']==witness_digest,'record is not bound to this candidate, freeze and package')
        ck(s['image']==W['image']==m['image'],'image differs'); P+=['witness: '+x for x in sandbox_problems(json.load(open(d+'/sandbox.json')),m,s['started'],s['ended'])]; ck(clock_ok(d),'clock not closed')
        ck(len(s['approvals'])==1,'needs exactly one approval'); require('witness',[json.load(open(os.path.join(d,a))) for a in s['approvals']],cand,fd)
        if sorted((w['id'],w['function']) for w in W['witness'])!=sorted(ids.items()): return P+['witness: roster differs from the released faults'],W
        E={x['id']:x for x in items}; state=build_states(R[1,'blinded']['cells'],R[2,'blinded']['cells'],faults); art={}
        for w in W['witness']:
            i,n=w['id'],w['function']; st,dg=state[i]; a=replayable(n,w['entry'],st)
            ck(w['entry']==E[i],f'entry of {i} differs from the package'); ck((w['build'],w['program_sha256'])==(st,dg),f'build of {i} differs from the frozen detection results')
            if a: art[f'{i}.R1.cell']=dg
            ck(a or w['replay'] is None,f'{i} has a replay that could not have run'); ck(classify_witness(n,w['entry'],st,w['replay'])==(w['validity'],w['why']),f'class of {i} does not follow from its record')
            q=witness_args(n,w['entry']); ck(w['in_stream']==(position(n,*q) if q and in_domain(n,*q) else None),f'stream position of {i}'); ck(w['differs_from_author']==author_mismatch(w['entry'],w['replay']),f'author comparison of {i}')
        P+=['witness: '+x for x in seal_problems(d,s,m,('results.json','sandbox.json','clock.json'),art)]
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as e: P.append(f'witness or freeze record missing or unreadable ({type(e).__name__})')
    except Refused as e: P.append('witness: '+str(e))
    return P,W
def decide(camp,cand,faults,code_digest,items,witness_digest,position,manifest=None):
    """Final decision. Any problem in either run, the freeze or the witness record gives REFUSED and two INCONCLUSIVE hypotheses."""
    m=manifest or json.load(open(os.path.join(B,CAND))); P,R,t=validate_detection(camp,cand,faults,code_digest,manifest=m); W=None
    try:
        if not P and json.load(open(camp+'/DETECTION-FREEZE.json'))!=detection_manifest(camp,cand): P.append('detection results changed after they were frozen')
    except (OSError,ValueError) as e: P.append(f'witness or freeze record missing or unreadable ({type(e).__name__})')
    if all(R.get((k,'blinded')) for k in(1,2)): q,W=validate_witness(camp,cand,faults,items,witness_digest,position,R,m); P+=q
    out=dict(problems=P,time_seconds=t)
    if P: return dict(status='REFUSED',H_A='INCONCLUSIVE',H_B='INCONCLUSIVE',**out)
    a=[c for c in R[1,'subjects']['cells'] if c['profile']=='R1']; seen=lambda c: True if c['verdict']=='DIVERGES' else False if c['verdict'].startswith('AGREES') else None; w={x['id']:x for x in W['witness']}
    def pub(stage):
        p={x['name']:x for x in R[1,stage]['public']}; b={h['name']:public_outcome(p[h['name']],h['test']) for h in hosts()}; T={n:SUBJ[n]['test'] for n in F}
        return b,{x['id']:public_detects(b[HOST_OF[x['function']]],public_outcome(p[x['id']],T[x['function']])) for x in(CTL['disclosed_faults'] if stage=='disclosed-public' else faults)}
    b1,dp=pub('disclosed-public'); b2,bp=pub('blinded-public')
    rows=[dict(id=c['cell'],function=c['function'],validity=w[c['cell']]['validity'],why=w[c['cell']]['why'],open_input=seen(c),public=bp[c['cell']][0],public_note=bp[c['cell']][1],witness_in_stream=w[c['cell']]['in_stream']) for c in R[1,'blinded']['cells'] if c['profile']=='R1']
    pos=lambda k: [r for r in rows if r['validity']=='valid' and r['witness_in_stream'] is k]
    return dict(status='DECIDED',H_A=decide_HA(a,True),bodies_diverging_R1=sum(c['verdict']=='DIVERGES' for c in a),H_B=decide_HB(rows,True),by_witness_position={str(k):dict(valid=len(pos(k)),open_input=sum(r['open_input'] is True for r in pos(k))) for k in(True,False)},
      host_baselines=dict(disclosed_public=b1,blinded_public=b2),disclosed_public={k:dict(detected=v[0],note=v[1]) for k,v in dp.items()},label='E2: public rule with its placeholder stub detector; the original private detector is not measured',rows=rows,**out)
