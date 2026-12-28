"""Recompute published aggregates and dispositions from the committed raw results. Runs no translated program.
usage: python3 -I reanalyse.py REPO PAPER.txt OUTDIR"""
import json,glob,os,re,collections,csv,hashlib,sys,yaml
repo,paper,out=sys.argv[1:4]; R=os.path.join(repo,'paper_experimental_results'); B=os.path.join(repo,'c11_language_features_benchmark')
RUNS={'T0.2':'2026-05-06T18-03-03','T0.8':'2026-05-10T00-24-35','combined':'2026-05-11T22-01-24'}
strip=lambda s: re.sub(r'/\*.*?\*/|//[^\n]*','',s,flags=re.S)
def load(run):
    o=[]
    for f in sorted(glob.glob(f'{R}/{run}/**/result.json',recursive=True)):
        r=json.load(open(f)); r['dir']=os.path.dirname(f); o.append(r)
    return o
D={k:load(v) for k,v in RUNS.items()}
def body(s):
    m=re.search(r'fn\s+main\s*\(\s*\)\s*\{',s)
    if not m: return None
    i=m.end();d=1;j=i
    while j<len(s) and d: d+=(s[j]=='{')-(s[j]=='}'); j+=1
    return ' '.join(s[i:j-1].split())
PURE=re.compile(r'^((std::)?process::)?(exit\(\s*\d+\s*\)\s*;?)?$')
BR=re.compile(r'\b(if|match|while|for|loop|assert\w*|debug_assert\w*|panic|unwrap|expect|then)\b')
S={}
for k,rs in D.items():
    c=collections.Counter(); per=collections.defaultdict(lambda:[0,0,0,0]); const=[];nob=[]
    for r in rs:
        p=per[r['llm_name']]; p[3]+=1
        for x in r['samples']:
            c['samples']+=1; c['compiled']+=x['target_compiled']; c['accepted']+=x['match']; c['stub_flagged']+=x['stub_detected']
            c['rejected_by_stub_detector_alone']+=bool(x['exit_codes_match'] and x['stdout_match'] and x['stub_detected'])
            c['accepted_with_inexact_stdout']+=bool(x['match'] and x['stdout_similarity']!=1)
            p[0]+=x['match'];p[1]+=x['target_compiled'];p[2]+=x['stub_detected']
            if x['match']:
                t=f"{r['dir']}/sample_{x['sample_index']:03d}/target.rs"; raw=open(t,'rb').read(); s=strip(raw.decode())
                rec=dict(model=r['llm_name'],test=r['test_name'],sample=x['sample_index'],file=os.path.relpath(t,repo),sha256=hashlib.sha256(raw).hexdigest(),accepted_in_cell=sum(y['match'] for y in r['samples']))
                b=body(s)
                if b is not None and PURE.match(b): const.append(rec)
                if not BR.search(s): nob.append(rec)
    S[k]=dict(run=RUNS[k],tests_times_models=len(rs),counts=dict(c),
      per_model={m:dict(SR=round(100*v[0]/(5*v[3]),1),CR=round(100*v[1]/(5*v[3]),1),SD=round(100*v[2]/(5*v[3]),1)) for m,v in per.items()},
      accepted_constant_programs=const,accepted_without_any_branch_or_assert=len(nob))
# dispositions for nonzero references
nz={}
for k in('T0.2','T0.8'):
    for r in D[k]:
        if r['source_exit_code']==0 and r['test_name']!='expressions/size_of_1': continue
        e=nz.setdefault(r['test_name'],{'reference_exit':r['source_exit_code']}).setdefault(k,collections.Counter())
        for x in r['samples']:
            e['no_compile' if not x['target_compiled'] else 'accepted' if x['match'] else f"exit_{x['target_exit_code']}"+('_stub_flagged' if x['stub_detected'] else '')]+=1
S['nonzero_reference_dispositions']=nz
# Table III
cell=collections.defaultdict(dict)
for r in D['T0.2']:
    a=cell[r['primary_feature']].setdefault(r['llm_name'],[0,0]); a[1]+=1; a[0]+=r['match']
order=['GPT-5.2-codex','Grok Code Fast 1','Mistral Codestral 2508','Claude Opus 4.5','Claude Sonnet 4.5','GPT-4 Turbo','GPT-4o','DeepSeek V3.2','Llama 3.1 70B','Gemma 3 12B Instruct','Llama 3.1 8B Instruct','GPT-4o mini']
mine=sorted(tuple(f'{a}/{b}' for a,b in (v[m] for m in order)) for v in cell.values())
txt=open(paper).read(); txt=txt[txt.index('Feature                        Codex'):txt.index('TABLE III: Language')]
pub=sorted(tuple(re.findall(r'\d+/\d+',l)) for l in txt.splitlines() if len(re.findall(r'\d+/\d+',l))==12)
cov={f:sum(v[0]>0 for v in m.values()) for f,m in cell.items()}
S['table_III']=dict(published_rows=len(pub),recomputed_rows=len(mine),multiset_equal=pub==mine,features_covered_by_more_than_6=sum(c>6 for c in cov.values()),covered_by_6_or_fewer=sum(c<=6 for c in cov.values()),min_coverage=min(cov.items(),key=lambda z:z[1]))
json.dump(S,open(out+'/reanalysis.json','w'),indent=1)
ref=json.load(open(out+'/reference_probe.json')); pubref={r['test_name']:r['source_exit_code'] for k in('T0.2','combined') for r in D[k]}
acc=collections.Counter()
for r in D['T0.2']: acc[r['test_name']]+=any(x['match'] for x in r['samples'])
with open(out+'/case_inventory.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow('case,feature,c11_section,c11_paragraph,c11_example,author,in_131,emits_stdout,code_lines,published_reference_exit,gcc_O0,gcc_O2,clang_O0,clang_O2,gcc_asan_ubsan,gcc_pedantic_errors,models_passing_T0.2,sha256'.split(','))
    for f in sorted(glob.glob(B+'/**/*.c',recursive=True)):
        d=os.path.dirname(f); n=os.path.relpath(d,B); m=yaml.safe_load(open(glob.glob(d+'/*.meta.yaml')[0])); raw=open(f,'rb').read(); s=strip(raw.decode()); q=ref[n]; st=m.get('std_source') or {}
        j=lambda v:' '.join(map(str,v or [])); comb=n.startswith('combined')
        pe=pubref[n]; w.writerow([n,j(m['features']['primary']),j(st.get('section')),j(st.get('clause')),j(st.get('example')),m['author'],not comb,'printf' in s,sum(1 for l in s.split('\n') if l.strip()),'TIMEOUT' if pe is None else pe]+[q[k]['exit'] for k in('gcc_O0','gcc_O2','clang_O0','clang_O2','gcc_asan_ubsan','gcc_pedantic_errors')]+['' if comb else acc[n],hashlib.sha256(raw).hexdigest()])
