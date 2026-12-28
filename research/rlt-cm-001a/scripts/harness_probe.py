"""Drive the unmodified upstream runner with synthetic candidates (no model calls).
usage: [PATH=scripts/shim:$PATH] python3 harness_probe.py REPO LABEL MODE OUTDIR [reference_probe.json]
MODE: empty | exit7 | const | near | wrong. Uses the public default stub detector, which always returns False."""
import sys,json,asyncio,re
from pathlib import Path
import os
up,label,mode=sys.argv[1:4]; out=os.path.abspath(sys.argv[4]); sys.argv[5:]=[os.path.abspath(a) for a in sys.argv[5:]]
sys.path.insert(0,up)
import os; os.chdir(up)
sys.dont_write_bytecode=True
from test_runner import runner
from test_runner.models import load_config
REF={}
if len(sys.argv)>5:
    for n,v in json.load(open(sys.argv[5])).items():
        q=v["clang_O0"]; f=next(Path("c11_language_features_benchmark",n).glob("*.c"))
        REF[f.read_text()]=(q["exit"],q.get("stdout","")) if isinstance(q["exit"],int) else (0,"")
class Fake:
    def invoke(self,messages):
        src=messages[1]["content"]
        class R: pass
        r=R()
        if mode=="empty": code="fn main() {}"
        elif mode=="const":
            m=re.sub(r"^.*?```c\n","",src,flags=re.S)[:-4]
            e,o=REF[m]
            code='fn main() { print!("{}", %s); std::process::exit(%d); }'%(json.dumps(o),e)
        elif mode=="near": code='fn main() { println!("PASS!"); }'
        elif mode=="wrong": code='fn main() { println!("FAIL"); }'
        elif mode=="exit7": code="fn main() { std::process::exit(7); }"
        r.content="```rust\n"+code+"\n```"
        return r
runner.create_chat_model=lambda c,t: Fake()
cfg=load_config(None).model_copy(update=dict(samples=1,max_retries=0,concurrency=2,output_dir=Path(out),executable_timeout=5.0,models_to_run=["gpt-4o"]))
tests=runner.discover_tests() if mode in("empty","const","exit7") else ["expressions/array_subscripting"]
s=asyncio.run(runner.run_full_benchmark(tests,cfg))
m=s.results_by_model["gpt-4o"]
json.dump(dict(label=label,mode=mode,total=m.total_tests,source_compiled=m.source_compiled,passed=len(m.passed),failed=m.failed),open(f"{out}/{label}.json","w"),indent=1)
print("RESULT",label,mode,f"{len(m.passed)}/{m.total_tests}","source_compiled",m.source_compiled)
