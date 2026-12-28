"""Compile (never run) published failing samples whose log mentions an edition, under 2015 and 2021.
usage: python3 -I edition_check.py REPO"""
import json,glob,os,re,subprocess,sys,tempfile
R=os.path.join(sys.argv[1],'paper_experimental_results'); o={}
for run in ('2026-05-06T18-03-03','2026-05-10T00-24-35'):
    q=o[run]={'mention_edition':0,'compiles_2015':0,'compiles_only_2021':[],'fails_both':0}
    for f in sorted(glob.glob(f'{R}/{run}/**/result.json',recursive=True)):
        r=json.load(open(f))
        for x in r['samples']:
            if not re.search(r'[Ee]dition 20|--edition|edition=',x['target_compile_errors'] or ''): continue
            q['mention_edition']+=1; ok=[]
            t=f"{os.path.dirname(f)}/sample_{x['sample_index']:03d}/target.rs"
            for e in('2015','2021'):
                with tempfile.TemporaryDirectory() as d: ok.append(subprocess.run(['rustc','--edition',e,'-F','unsafe_code','--emit=metadata','--crate-type=bin','--out-dir',d,t],capture_output=True).returncode==0)
            if ok[0]: q['compiles_2015']+=1
            elif ok[1]: q['compiles_only_2021'].append([r['llm_name'],r['test_name'],x['sample_index']])
            else: q['fails_both']+=1
print(json.dumps(o,indent=1))
