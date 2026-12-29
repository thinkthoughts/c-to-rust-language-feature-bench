"""usage: python3 candidate-4/seal.py [--write]     digests of the candidate record and its evidence"""
import glob,hashlib,json,os,sys
os.chdir(os.path.dirname(os.path.abspath(__file__))); h=lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest()
now={p:h(p) for p in sorted(glob.glob('**/*',recursive=True)) if os.path.isfile(p) and p!='SEAL.json'}
if '--write' in sys.argv: json.dump(now,open('SEAL.json','w'),indent=1)
ok=json.load(open('SEAL.json'))==now; print('seal',h('SEAL.json'),'OK' if ok else 'FAIL',len(now),'files'); sys.exit(not ok)
