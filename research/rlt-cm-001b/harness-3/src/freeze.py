"""usage: freeze.py write | check      Candidate manifest: every harness file, the ledgers, the registered inputs, the sandbox flags and the image digest."""
import json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from core import *; import sandbox as S
c=os.path.join(B,CAND)
if sys.argv[1]=='write': os.makedirs(os.path.dirname(c),exist_ok=True); json.dump(dict(candidate='RLT-CM-001B harness candidate 3',image=S.pins()['image']['digest'],flags=S.flags(),files=listing()),open(c,'x'),indent=1); print(fsha(c))
else:
    try: print('candidate',verify_candidate(),'UNCHANGED')
    except Refused as e: raise SystemExit('CHANGED: '+str(e))
