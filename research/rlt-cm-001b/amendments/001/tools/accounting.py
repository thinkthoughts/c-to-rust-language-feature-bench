"""Exact planned ledger for one run and for both runs. Pure arithmetic.
usage: python3 -I accounting.py > accounting.json"""
import json,os
base=os.path.normpath(os.path.dirname(os.path.abspath(__file__))+'/../../..'); L=lambda f: json.load(open(f'{base}/frozen/{f}.json'))
S,I,C,P=L('subjects')['functions'],L('inputs'),L('controls'),L('plan')
F=list(S); N={n:I[n]['comparisons'] for n in F}; T=sum(N.values()); b={n:S[n]['distinct_bodies'] for n in F}
R=[]
def row(stage,cells,comps,exact,rust=0,c=0,replay=0,note=''): R.append(dict(stage=stage,cells=cells,comparisons=comps,comparisons_are='exact' if exact else 'upper limit',rust_compilations=rust,c_compilations=c,single_input_replays_max=replay,note=note))
row('oracle consistency C2-C6 against C1',30,5*T,True,c=36,note='6 functions x 6 C builds')
row('K01 correct references, R1 and R2',12,2*T,True,rust=12)
row('D01-D06 disclosed faults, R1 and R2',12,2*T,False,rust=12,replay=12)
sp=C['special_controls']
for s in sp:
    n=s.get('comparisons',N[s['function']]); div=any('DIVERGES' in e for e in s['expected'].values())
    row(f"{s['id']} {s['purpose']}, R1 and R2",2,2*n,s['id']=='K03',rust=2,replay=2 if div and s['id']!='K11' else 1 if s['id']=='K11' else 0)
row('K06 one comparison skipped, cb0 reference body, R1',1,N['cb0']-1,True,note='reuses the K01 build; absent from plan.json')
row('K07 digest refusals',3,0,True,note='subject, C file, input stream; refused before compilation')
row('subjects, R1 and R2',2*sum(b.values()),2*sum(b[n]*N[n] for n in F),False,rust=2*sum(b.values()),replay=2*sum(b.values()),note='exact for every body that stays below the divergence cap')
row('blinded faults, R1 and R2',60,2*5*T,False,rust=60,replay=60)
row('blinded witness validity replays, R1',30,30,True,note='reuses R1 builds; counted apart from detection')
row('K09 empty program, public harness',131,0,True,rust=131,c=131,note='runner compiles C once per test; scored on exit and stdout')
row('faults through public harness',36,0,True,rust=36,c=36,note='6 disclosed + 30 blinded')
k=('cells','comparisons','rust_compilations','c_compilations','single_input_replays_max'); tot={z:sum(r[z] for r in R) for z in k}
tot['comparisons_including_replays']=tot['comparisons']+tot['single_input_replays_max']
old=P['first_run_upper_limit']; sb={n:(I[n]['boundary_count']+I[n]['sample_count'])*8 for n in F if I[n]['kind']=='sampled'}
print(json.dumps(dict(one_run=R,one_run_total=tot,both_runs_total={z:2*v for z,v in tot.items()},
 reconciliation_with_plan_json=dict(plan_first_run_upper_limit=old,added_K06=N['cb0']-1,added_witness_validity_replays=30,added_divergence_replays_max=tot['single_input_replays_max'],sum=old+N['cb0']-1+30+tot['single_input_replays_max'],matches=old+N['cb0']-1+30+tot['single_input_replays_max']==tot['comparisons_including_replays']),
 input_stream_bytes=dict(**sb,total=sum(sb.values())),limits=P['limits'],
 arithmetic_consequences=dict(minimum_average_comparisons_per_second_to_fit_12h=-(-tot['comparisons_including_replays']//43200)),
 excluded_from_ledger='S01-S09 sandbox probes and image build; recorded separately with actual figures'),indent=1))
