"""Corrected ledger. Starts from Amendment-001's ledger and applies named changes only. Pure arithmetic.
usage: python3 -I accounting.py > ../accounting.json"""
import json,os
base=os.path.normpath(os.path.dirname(os.path.abspath(__file__))+'/../../..'); L=lambda f: json.load(open(f'{base}/{f}'))
A=L('amendments/001/accounting.json'); N=L('frozen/inputs.json'); cb0=N['cb0']['comparisons']
tag={'oracle':'oracle','K01':'K01','D01-D06':'D01-D06','K03':'K03','K04':'K04','K05':'K05','K08':'K08','K11':'K11','K06':'K06'}; R=[]
for r in A['one_run']:
    r=dict(r); k=next((t for t in tag if r['stage'].startswith(t)),None)
    if k: r.update(cells_stage=k,open_stage=True)
    r['gate']='witness-package-release' if 'witness' in r['stage'] else 'code-package-release' if r['stage'].startswith('blinded') else 'subject-execution' if r['stage'].startswith(('subjects','faults through')) else 'open: disclosed control'
    if r['stage'].startswith('faults through'):
        x=dict(r); r.update(stage='6 disclosed faults through public harness',cells=6,rust_compilations=6,c_compilations=6,note='host files are model-generated translations'); x.update(stage='30 blinded faults through public harness',cells=30,rust_compilations=30,c_compilations=30,gate='code-package-release',note='host files are model-generated translations'); R+=[r,x]; continue
    if 'witness' in r['stage']: once=r; continue
    R.append(r)
    if k=='K06': R.append(dict(stage='K06b one comparison skipped and one repeated, cb0 reference body, R1',cells=1,comparisons=cb0,comparisons_are='exact',rust_compilations=0,c_compilations=0,single_input_replays_max=0,note='same count as registered; reuses the K01 build; added by Amendment-002',cells_stage='K06b',open_stage=True,gate='open: disclosed control'))
for r in R:                                   # harness builds: one bridge and one link per candidate build, one link per C pair, three objects per run
    pub='public harness' in r['stage']; r['harness_builds']=30 if r.get('cells_stage')=='oracle' else 0 if pub else 2*r['rust_compilations']
R[0]['harness_builds']+=3; R[0]['note']+='; harness builds include the 3 shared objects'
ks=('cells','comparisons','rust_compilations','c_compilations','single_input_replays_max','harness_builds'); T={k:sum(r[k] for r in R) for k in ks}; T['comparisons_including_replays']=T['comparisons']+T['single_input_replays_max']
both={k:2*v for k,v in T.items()}; full=dict(both); full['comparisons']+=30; full['comparisons_including_replays']+=30; full['cells']+=30
old=A['one_run_total']['comparisons_including_replays']; K=2*sum(v['comparisons'] for v in N.values())
print(json.dumps(dict(one_run=R,one_run_total=T,once_after_both_runs=once,both_runs_total=full,
 reconciliation_with_amendment_001=dict(amendment_001_one_run=old,added_K06b=cb0,moved_out_witness_replays=-30,sum=old+cb0-30,matches=old+cb0-30==T['comparisons_including_replays'],amendment_001_both_runs=A['both_runs_total']['comparisons_including_replays'],
  both_runs_change=full['comparisons_including_replays']-A['both_runs_total']['comparisons_including_replays'],both_runs_matches=full['comparisons_including_replays']==A['both_runs_total']['comparisons_including_replays']+2*cb0-30),
 open_stages_one_run=dict(comparisons=sum(r['comparisons'] for r in R if r['gate'].startswith('open')),rust_compilations=sum(r['rust_compilations'] for r in R if r['gate'].startswith('open'))),
 outside_the_two_runs=dict(calibration=dict(comparisons=K,cells=12,rust_compilations=12,rule='K01 only, once, before the candidate is frozen'),development_tests='logged with actual figures; never cited as results',fingerprint_values='inputs hashed by the independent prefix program are counted as hashed values and never as comparisons',segments='each separately approved segment repeats S01-S09 and the 36 + 3 reference and harness builds; repeats are logged as overhead'),
 limits=A['limits']|dict(tmpfs_gib_effective=2),arithmetic_consequences=dict(minimum_average_comparisons_per_second_to_fit_12h=-(-T['comparisons_including_replays']//43200))),indent=1))
