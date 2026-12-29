"""Runs the unmodified public benchmark runner inside the sandbox with fixed candidates instead of a model. E2 evidence only.
Reads {"programs": {test: rust source} | null for the empty program on all tests, "exe_timeout": s} on stdin."""
import asyncio,json,os,sys,time
from pathlib import Path
J=json.load(sys.stdin); T=time.time(); sys.path[:0]=['/bench','/opt/py']; os.chdir('/bench'); sys.pycache_prefix='/scratch/pyc'
from test_runner import runner
from test_runner.models import load_config
P=J['programs']; tests=runner.discover_tests() if P is None else sorted(P); by={Path('c11_language_features_benchmark',t).joinpath(t.split('/')[-1]+'.c').read_text():s for t,s in (P or {}).items()}
class Fixed:
    def invoke(self,m):
        q=m[1]['content']; code='fn main() {}' if P is None else next(s for c,s in by.items() if c in q)
        return type('R',(),{'content':'```rust\n'+code+'\n```'})()
runner.create_chat_model=lambda c,t: Fixed()
o=Path('/scratch/out'); cfg=load_config(None).model_copy(update=dict(samples=1,max_retries=0,concurrency=2,output_dir=o,executable_timeout=float(J['exe_timeout']),models_to_run=['gpt-4o']))
s=asyncio.run(runner.run_full_benchmark(tests,cfg)).results_by_model['gpt-4o']; R={}
for f in o.rglob('result.json'):
    r=json.loads(f.read_text()); x=r['samples'][0] if r['samples'] else {}
    R[r['test_name']]=dict(source_compiled=r['source_compiled'],source_exit=r['source_exit_code'],target_compiled=x.get('target_compiled'),target_exit=x.get('target_exit_code'),accepted=r['match'])
print(json.dumps(dict(total=s.total_tests,accepted=sorted(s.passed),results=dict(sorted(R.items())),wall=round(time.time()-T,3))))
