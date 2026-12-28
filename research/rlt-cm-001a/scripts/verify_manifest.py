"""Verify upstream pin and all recorded digests. usage: python3 -I verify_manifest.py UPSTREAM_CHECKOUT"""
import json,hashlib,os,subprocess,sys
here=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); up=sys.argv[1]
m=json.load(open(here+'/SOURCE-MANIFEST.json')); bad=0
h=lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest()
g=lambda a: subprocess.run(['git','-C',up,'rev-parse',a],capture_output=True,text=True).stdout.strip()
def chk(n,a,b):
    global bad
    if a!=b: bad+=1; print('MISMATCH',n,a,b)
chk('commit',g('HEAD'),m['upstream']['commit']); chk('tree',g('HEAD^{tree}'),m['upstream']['tree'])
for p,d in m['upstream']['git_objects'].items(): chk(p,g('HEAD:'+p),d)
for p,d in m['upstream']['sha256'].items(): chk(p,h(f'{up}/{p}'),d)
for p,d in m['package_sha256'].items(): chk(p,h(f'{here}/{p}'),d)
print('FAIL' if bad else 'OK',bad,'mismatches'); sys.exit(bool(bad))
