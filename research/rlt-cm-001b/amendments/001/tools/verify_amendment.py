"""usage: python3 amendments/001/tools/verify_amendment.py [--write-manifest]"""
import glob,hashlib,json,os,subprocess,sys
REG='fde5e73a21d96914042cc5719449e83ecd3e47f5'; a=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); base=os.path.dirname(os.path.dirname(a)); os.chdir(a)
g=lambda *z: subprocess.run(['git','-C',base,*z],capture_output=True,text=True).stdout; h=lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest(); bad=0
def ck(n,ok):
    global bad; bad+=not ok; print('ok  ' if ok else 'FAIL',n)
if '--write-manifest' in sys.argv:
    json.dump({p:h(p) for p in sorted(glob.glob('**/*',recursive=True)) if os.path.isfile(p) and p!='MANIFEST.json'},open('MANIFEST.json','w'),indent=1)
ck('amendment digests',all(h(p)==d for p,d in json.load(open('MANIFEST.json')).items()))
names=[l for l in g('ls-tree','-r','--name-only',REG,'--','.').splitlines()]
ck(f'{len(names)} registered files equal {REG[:7]}',len(names)>0 and all(g('rev-parse',f'{REG}:./{p}').strip()==g('hash-object',f'{base}/{p}').strip() for p in names))
ck('registration commit is an ancestor',subprocess.run(['git','-C',base,'merge-base','--is-ancestor',REG,'HEAD']).returncode==0)
ck('all later changes are inside amendments/',all(l.startswith('research/rlt-cm-001b/amendments/') for l in g('diff','--name-only',REG,'HEAD').splitlines()))
r=lambda *z: subprocess.run([sys.executable,*z],capture_output=True,text=True).stdout
ck('coverage.json recreated',r('tools/coverage.py')==open('coverage.json').read()); ck('accounting.json recreated',r('-I','tools/accounting.py')==open('accounting.json').read())
print('RESULT','FAIL' if bad else 'OK'); sys.exit(bool(bad))
