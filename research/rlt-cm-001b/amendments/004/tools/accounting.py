"""Ledger for candidate 4. Takes Amendment-003's ledger and applies named changes only. Pure arithmetic.
usage: python3 -I accounting.py > ../accounting.json"""
import json,os
base=os.path.normpath(os.path.dirname(os.path.abspath(__file__))+'/../../..'); A=json.load(open(base+'/amendments/003/accounting.json')); K=A['outside_the_two_runs']['calibration']['comparisons_each']
o=A['outside_the_two_runs']; o['calibration']=dict(comparisons_each=K,done_before_this_amendment=3,planned_for_candidate_4=1,comparisons_total=4*K,rule='K01 only, once per candidate, before it is frozen')
o['candidate_3_control_runs']='2 runs, 108,083,599,132 comparisons each; superseded, preserved, never combined with candidate 4'; o['candidate_2_control_runs']=o['candidate_2_control_runs'].replace('candidate 3','candidate 3 or 4')
A['adjudication_controls']=int(open(base+'/harness-4/tests/negatives.py').read().split('EXPECTED=')[1].split()[0])
A['changes_from_amendment_003']='No segment, cell, comparison, replay, compilation or limit changes. One more calibration, two superseded control runs listed, and more adjudication controls, which start no container.'
print(json.dumps(A,indent=1))
