"""usage: freeze.py write | check      Candidate manifest: every harness file, the ledger, the registered inputs and the image digest."""
import json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from core import *
def listing():
    o={}
    for root in('harness','amendments/002','frozen'):
        for r,ds,fs in os.walk(os.path.join(B,root)):
            ds[:]=sorted(d for d in ds if d!='__pycache__')
            for f in sorted(fs): p=os.path.join(r,f); o[os.path.relpath(p,B)]=fsha(p)
    o['amendments/001/coverage.json']=fsha(B+'/amendments/001/coverage.json'); return dict(sorted(o.items()))
c=B+'/candidate/CANDIDATE.json'; now=dict(candidate='RLT-CM-001B harness candidate 2',image=S.pins()['image']['digest'],files=listing())
if sys.argv[1]=='write': os.makedirs(B+'/candidate',exist_ok=True); json.dump(now,open(c,'x'),indent=1); print(fsha(c))
else:
    was=json.load(open(c)); d=sorted(k for k in was['files'].keys()|now['files'].keys() if was['files'].get(k)!=now['files'].get(k)); print('candidate',fsha(c),'UNCHANGED' if was==now else f'CHANGED {d}'); sys.exit(was!=now)
