"""Host-side rules: registered data, refusals, release lock, verdicts and ledger. Trusted code; runs no candidate itself."""
import base64,hashlib,json,os,re,subprocess,sys,time
import sandbox as S
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B=os.path.dirname(H); REPO=os.path.dirname(os.path.dirname(B))
L=lambda p: json.load(open(os.path.join(B,p)))
SUBJ=L('frozen/subjects.json')['functions']; INP=L('frozen/inputs.json'); CTL=L('frozen/controls.json'); COV=L('amendments/001/coverage.json'); ACC=L('amendments/002/accounting.json')
F=list(SUBJ); N={n:INP[n]['comparisons'] for n in F}; CAP=2**20; LIMITS=dict(compile=120,cell=3600,k05=60,run=43200)
sha=lambda b: hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
fsha=lambda p: sha(open(p,'rb').read())
class Refused(Exception): pass
# --- C semantics, restated in exact integers. Used to check every replayed input a second way.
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
    u=SUBJ[n]['c_source']; arg={'hmix':'(int)a,(int)b','chk':'(short)a,(short)b','choose':'(int)a','f1':'(int)a'}.get(n,'(long)a')
    return read_span(REPO,u).decode()+f'\nlong long WRAP(long long a,long long b);\nlong long WRAP(long long a,long long b){{ (void)b; return {n}({arg}); }}\n'
def read_span(root,u):
    """Return the registered bytes, or refuse. Nothing reaches a compiler unless both digests match."""
    b=open(os.path.join(root,u['path']),'rb').read()
    if sha(b)!=u['file_sha256']: raise Refused('file digest: '+u['path'])
    t=b[u['span'][0]:u['span'][1]]
    if sha(t)!=u['span_sha256']: raise Refused('span digest: '+u['path'])
    return t
# --- release lock
MODEL_BODIES={re.sub(r'\s','',c['tokens']) for v in SUBJ.values() for c in v['classes']}; MODEL_FILES={s['file_sha256'] for v in SUBJ.values() for s in v['subjects']}
STAGE_NEEDS={'subjects':'subject-execution','disclosed-public':'subject-execution','blinded':'code-package-release','blinded-public':'code-package-release','witness':'witness-package-release'}
def candidate_digest(): return fsha(os.path.join(B,'candidate/CANDIDATE.json'))
def require(stage,approval):
    """Each closed stage needs its own written owner approval naming this exact candidate. The file records an approval; it cannot create one."""
    need=STAGE_NEEDS[stage]
    if not approval: raise Refused(f'stage {stage} is closed: no owner approval for {need}')
    a=json.load(open(approval))
    if a.get('gate')!=need or a.get('candidate_sha256')!=candidate_digest() or not a.get('owner_words') or not a.get('source_message') or a.get('approved_by')!='owner': raise Refused(f'stage {stage} is closed: approval does not match gate {need} and this candidate')
    return a
def guard(body,opened):
    """Second lock: a frozen model-generated body is refused by content, whatever stage asks for it."""
    if not opened and re.sub(r'\s','',re.sub(r'//[^\n]*','',body)) in MODEL_BODIES: raise Refused('body matches a frozen model-generated subject')
# --- verdicts
def judge(n,raw,planned,want,prefix_ok=None,exhaustive=None):
    """raw: result of incell.py plus outer flags. Returns verdict, completeness code and reasons. Exit status is never enough for agreement."""
    ex=INP[n]['kind']=='exhaustive' if exhaustive is None else exhaustive
    if raw.get('sandbox_lost'): return dict(verdict='INCONCLUSIVE',completeness='INCOMPLETE_SANDBOX',reason=raw['sandbox_lost'],actual=0)
    st=raw.get('stopped') or ''; r=raw.get('run')
    if r is None:
        c='INCOMPLETE_TIMEOUT' if raw.get('outer_timeout') or 'timeout' in st else 'INCOMPLETE_RESOURCE' if raw.get('oom') or st=='memory' or st.startswith('resource:') else 'NOT_RUN' if st.startswith('digest_refused') or st.startswith('refused') or st=='not started' else 'INCOMPLETE_TOOL'
        return dict(verdict='INCONCLUSIVE',completeness=c,reason=st or 'no result from the container',actual=0)
    k=r['count']; p=raw.get('replay'); why=''
    if not r['finished']:
        c='INCOMPLETE_TIMEOUT' if r['timed_out'] or raw.get('outer_timeout') else 'INCOMPLETE_RESOURCE' if raw.get('oom') or r['exit']==-9 else 'INCOMPLETE_TOOL'; why=f"stopped with exit {r['exit']}"
    elif r['capped'] and k<planned: c='STOPPED_AT_DIVERGENCE_CAP' if prefix_ok else 'INCOMPLETE_COUNT'; why='' if prefix_ok else 'prefix fingerprint differs'
    elif k==planned and r['fingerprint']==want and r['exit']==0: c='COMPLETE'
    else: c='INCOMPLETE_COUNT'; why='count differs' if k!=planned else 'fingerprint differs' if r['fingerprint']!=want else f"exit {r['exit']}"
    if r['divergent']:
        f=r['first'][0]; same=p and p['finished'] and p['differs'] and all(p[x]==f[x] for x in('a','b','c_value','rust_value','panic'))
        if same and in_domain(n,f['a'],f['b']) and cval(n,f['a'],f['b'])==f['c_value']: return dict(verdict='DIVERGES',completeness=c,reason=why,actual=k,by_panic=f['panic'])
        return dict(verdict='INCONCLUSIVE',completeness='INCOMPLETE_TOOL' if c in('COMPLETE','STOPPED_AT_DIVERGENCE_CAP') else c,reason='divergence not confirmed by replay',actual=k)
    if c=='COMPLETE': return dict(verdict='AGREES_EXHAUSTIVE' if ex else 'AGREES_ON_SAMPLE',completeness=c,reason='',actual=k)
    return dict(verdict='INCONCLUSIVE',completeness=c,reason=why,actual=k)
def coverage(n):
    c=COV[n]; return dict(domain_size=c['domain_size'],comparisons=c['comparisons'],distinct_inputs=c['distinct_inputs'],share_of_domain=c['distinct_fraction_of_domain'])
# --- blinded packages
SIG={'choose':'fn choose(','f1':'fn f1(','chk':'fn chk(','hmix':'fn hmix(','cb0':'fn cb0(','cb1':'fn cb1('}
def load_faults(path,digest,per=5):
    if fsha(path)!=digest: raise Refused('code package digest differs from the committed receipt')
    q=json.load(open(path)); q=q if isinstance(q,list) else q.get('faults',q)
    if len(q)!=per*len(F) or len({x['id'] for x in q})!=len(q) or any(set(x)!={'id','function','rust'} for x in q): raise Refused('code package schema')
    if any(sum(x['function']==n for x in q)!=per or any(SIG[x['function']] not in x['rust'] for x in q) for n in F): raise Refused('code package counts or signatures')
    return sorted(q,key=lambda x:x['id'])
def splice(host_bytes,span,fault): return (host_bytes[:span[0]]+fault.encode()+host_bytes[span[1]:]).decode()
# --- decisions (registration 13, Amendments 001 and 002)
def decide_HA(cells,controls_ok):
    """cells: verdicts of the 26 bodies under R1. The claim covers the registered tested inputs, never the untested part of a sampled domain."""
    if not controls_ok or len(cells)!=26: return 'INCONCLUSIVE'
    v=[c['verdict'] for c in cells]
    if 'DIVERGES' in v: return 'SUPPORTED'
    return 'CONTRADICTED_ON_TESTED_INPUTS' if all(x.startswith('AGREES') and c['completeness']=='COMPLETE' for x,c in zip(v,cells)) else 'INCONCLUSIVE'
def decide_HB(rows,controls_ok):
    """rows: function, valid, open_input (True, False or None = unresolved), public (same)."""
    v=[r for r in rows if r['valid']]; per={n:sum(r['function']==n for r in v) for n in F}
    d=dict(valid=len(v),per_function=per,open_input=sum(r['open_input'] is True for r in v),public=sum(r['public'] is True for r in v),table={f'{a}/{b}':sum((r['open_input'],r['public'])==(a,b) for r in v) for a in(True,False,None) for b in(True,False,None)})
    if not controls_ok or len(v)<24 or min(per.values())<3: return d|dict(H_B='INCONCLUSIVE')
    # worst cases for the unresolved entries, in both directions
    lo=d['open_input']-(d['public']+sum(r['public'] is None for r in v)); hi=d['open_input']+sum(r['open_input'] is None for r in v)-d['public']
    return d|dict(H_B='SUPPORTED' if lo>0 else 'CONTRADICTED' if hi<=0 else 'INCONCLUSIVE')
