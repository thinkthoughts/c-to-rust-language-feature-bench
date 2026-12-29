"""usage: python3 amendments/003/tools/verify_003.py [--write-manifest]"""
import glob,hashlib,json,os,subprocess,sys
AT='b17bf86137e07dfbab5e064d5b147c8799a83cfc'; a=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); base=os.path.dirname(os.path.dirname(a)); bad=0
g=lambda *z: subprocess.run(['git','-C',base,*z],capture_output=True,text=True); h=lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest()
def ck(n,ok):
    global bad; bad+=not ok; print('ok  ' if ok else 'FAIL',n)
os.chdir(a); files=[p for p in sorted(glob.glob('**/*',recursive=True)) if os.path.isfile(p) and p!='MANIFEST.json' and '__pycache__' not in p]
if '--write-manifest' in sys.argv: json.dump({p:h(p) for p in files},open('MANIFEST.json','w'),indent=1)
ck('amendment digests',json.load(open('MANIFEST.json'))=={p:h(p) for p in files})
ck('ancestor '+AT[:7],g('merge-base','--is-ancestor',AT,'HEAD').returncode==0)
ck('nothing present at '+AT[:7]+' was changed or removed (candidates 1 and 2, evidence, reviews, registration)',not [l for l in g('diff','--name-status',AT).stdout.splitlines() if not l.startswith('A\t')] and g('rev-parse',AT).returncode==0)
ck('accounting.json recreated',subprocess.run([sys.executable,'-I','tools/accounting.py'],capture_output=True,text=True).stdout==open('accounting.json').read())
print('RESULT','FAIL' if bad else 'OK'); sys.exit(bool(bad))
