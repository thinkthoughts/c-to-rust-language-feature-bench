"""Ledger per segment, per run and for both runs. Starts from Amendment-002 and applies named changes only. Pure arithmetic.
usage: python3 -I accounting.py > ../accounting.json"""
import json,os
base=os.path.normpath(os.path.dirname(os.path.abspath(__file__))+'/../../..'); L=lambda f: json.load(open(f'{base}/{f}'))
A=L('amendments/002/accounting.json'); N={k:v['comparisons'] for k,v in L('frozen/inputs.json').items()}; S=L('frozen/subjects.json')['functions']
q=lambda cells,comp,rep,rust,build,exact: dict(cells=cells,comparisons=comp,replays_max=rep,rust_compilations=rust,harness_builds=build,exact=exact)
ctl={r['cells_stage']:q(r['cells'],r['comparisons'],r['single_input_replays_max'],r['rust_compilations'],r['harness_builds']-(3 if r['cells_stage']=='oracle' else 0),r['comparisons_are']=='exact') for r in A['one_run'] if r.get('open_stage')}
new={'NC1':q(1,N['cb0'],1,0,0,False),'NC2':q(1,N['cb1'],1,0,0,True),'NC3-NC5':q(3,3*N['cb0'],3,3,6,True)}; ctl.update(new)
row=lambda t: next(r for r in A['one_run'] if r['stage'].startswith(t)); g=lambda t: (lambda r:q(r['cells'],r['comparisons'],r['single_input_replays_max'],r['rust_compilations'],r['harness_builds'],False))(row(t))
ref={'c-reference':36,'harness-c':3,'harness-objcopy':36}; no=dict.fromkeys(ref,0); hosts=len({next(z['file_sha256'] for z in v['subjects'] if z['path']==v['host_for_faults']) for v in S.values()})
seg={'controls':dict(gate=[],stages=ctl,reference_build=ref,public_containers=5,public_programs=131+4,extra_replays=2),
 'subjects':dict(gate=['subject-execution'],stages={'subjects':g('subjects')},reference_build=ref,public_containers=0,public_programs=0,extra_replays=0),
 'disclosed-public':dict(gate=['subject-execution'],stages={},reference_build=no,public_containers=hosts+6,public_programs=hosts+6,baselines=hosts,extra_replays=0),
 'blinded':dict(gate=['code-package-release'],stages={'blinded':g('blinded')},reference_build=ref,public_containers=0,public_programs=0,extra_replays=0),
 'blinded-public':dict(gate=['subject-execution','code-package-release'],stages={},reference_build=no,public_containers=hosts+30,public_programs=hosts+30,baselines=hosts,extra_replays=0)}
def tot(s):
    v=s['stages'].values(); r=s['reference_build']; f=lambda k: sum(x[k] for x in v)
    return dict(cells=f('cells'),comparisons=f('comparisons'),single_input_replays_max=f('replays_max')+s['extra_replays'],rust_compilations=f('rust_compilations')+s['public_programs'],c_compilations=r['c-reference']+s['public_programs'],harness_builds=f('harness_builds')+r['harness-c'],symbol_localizations=r['harness-objcopy'],public_containers=s['public_containers'],sandbox_verifications=1)
for s in seg.values(): s['total']=tot(s)
T={k:sum(s['total'][k] for s in seg.values()) for k in seg['controls']['total']}; T['comparisons_including_replays']=T['comparisons']+T['single_input_replays_max']
both={k:2*v for k,v in T.items()}; full=dict(both,comparisons=both['comparisons']+30,cells=both['cells']+30,comparisons_including_replays=both['comparisons_including_replays']+30,sandbox_verifications=both['sandbox_verifications']+1)
o=A['one_run_total']; nc=sum(x['comparisons'] for x in new.values()); K=2*sum(N.values())
adds=dict(comparisons=nc,single_input_replays_max=5+2,rust_compilations=3+4+2*hosts,c_compilations=4+2*hosts+2*36,harness_builds=6+2*3)
print(json.dumps(dict(segments=seg,one_run_total=T,both_runs_total=full,both_runs_note='adds 30 witness replays, done once, and one sandbox verification',
 reconciliation_with_amendment_002=dict(one_run_before={k:o[k] for k in adds},added=adds,matches=all(o[k]+adds[k]==T[k] for k in adds),reasons=dict(comparisons='negative controls NC1-NC5',single_input_replays_max='5 for NC1-NC5 and 2 for NC6',rust_compilations='3 for NC3-NC5, 4 hand-written programs for NC7, unmodified hosts in two segments',c_compilations='4 for NC7, unmodified hosts in two segments, reference build repeated in the subject and blinded segments',harness_builds='6 for NC3-NC5, 3 objects repeated in two segments'),
  first_listed_here=dict(symbol_localizations='36 in each segment that builds the C references; candidate 2 did this without listing it',public_containers='one container per public program, except K09, which runs 131 programs in one')),
 outside_the_two_runs=dict(calibration=dict(comparisons_each=K,done_before_this_amendment=2,planned_for_candidate_3=1,comparisons_total=3*K,rule='K01 only, once per candidate, before it is frozen; this replaces "once"'),candidate_2_control_runs='2 runs, 108,015,439,174 comparisons each; superseded, preserved, never combined with candidate 3',candidate_1_control_run='1 run, 86,540,602,699 comparisons; failed, preserved',development_tests='logged with actual figures; never cited as results',fingerprint_values='inputs hashed by the independent prefix program; counted apart from comparisons'),
 adjudication_controls=int(open(base+'/harness-3/tests/negatives.py').read().split('EXPECTED=')[1].split()[0]),
 limits=dict(A['limits'],accounting='12 h covers all five segments of one run, 24 h covers both runs and the witness step; every attempt counts, and an attempt that never closed is charged up to the limit of the job in progress')),indent=1))
