"""Recreate every frozen file and check the package. Compiles and runs no C or Rust.
usage: python3 tools/verify_package.py [--write-manifest]"""
import hashlib,json,os,subprocess,sys,tempfile,shutil,glob
here=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); repo=os.path.dirname(os.path.dirname(here)); os.chdir(here)
h=lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest(); bad=[]
g=lambda *a: subprocess.run(['git','-C',repo,*a],capture_output=True,text=True).stdout.strip()
def ck(n,ok):
    print('ok  ' if ok else 'FAIL',n)
    if not ok: bad.append(n)
if '--write-manifest' in sys.argv:
    json.dump({p:h(p) for p in sorted(glob.glob('**/*',recursive=True)) if os.path.isfile(p) and p!='MANIFEST.json' and '__pycache__' not in p},open('MANIFEST.json','w'),indent=1)
ck('package digests',all(os.path.isfile(p) and h(p)==d for p,d in json.load(open('MANIFEST.json')).items()))
d=json.load(open('frozen/dependencies.json'))['repository']
for p,o in d['git_objects'].items(): ck('unchanged since intake: '+p,g('rev-parse','HEAD:'+p)==o and not g('status','--porcelain','--',p))
ck('changes since intake confined to 001B',all(l.startswith('research/rlt-cm-001b/') for l in g('diff','--name-only',d['intake_commit'],'HEAD').splitlines()))
run=lambda *a: subprocess.run([sys.executable,*a],capture_output=True,text=True)
ck('subjects.json recreated',run('-I','tools/freeze_subjects.py',repo).stdout==open('frozen/subjects.json').read())
ck('inputs.json recreated',run('-I','tools/freeze_inputs.py').stdout==open('frozen/inputs.json').read())
ck('domain_review.json recreated',run('tools/domain_review.py').stdout==open('frozen/domain_review.json').read())
with tempfile.TemporaryDirectory() as t:
    for f in('subjects','inputs'): shutil.copy(f'frozen/{f}.json',t)
    run('-I','tools/build_plan.py',t)
    for f in('controls','plan'): ck(f+'.json recreated',os.path.exists(f'{t}/{f}.json') and open(f'{t}/{f}.json').read()==open(f'frozen/{f}.json').read())
print('RESULT','FAIL' if bad else 'OK'); sys.exit(bool(bad))
