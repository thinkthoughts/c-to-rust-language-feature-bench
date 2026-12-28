"""Compile and run every upstream C reference under several toolchains.
usage: python3 -I reference_probe.py REPO OUT.json"""
import glob,os,subprocess,json,tempfile,sys
repo,out=sys.argv[1:3]; B=os.path.join(repo,'c11_language_features_benchmark')
atomic=os.path.dirname(subprocess.run(['gcc','-print-file-name=libatomic.so'],capture_output=True,text=True).stdout.strip())
A=['-L'+atomic,'-latomic']
cfg={'gcc_O0':['gcc','-std=c11'],'gcc_O2':['gcc','-std=c11','-O2'],'clang_O0':['clang','-std=c11'],'clang_O2':['clang','-std=c11','-O2'],
 'gcc_asan_ubsan':['gcc','-std=c11','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all'],
 'gcc_pedantic_errors':['gcc','-std=c11','-pedantic-errors']}
res={}
for f in sorted(glob.glob(B+'/**/*.c',recursive=True)):
    n=os.path.dirname(f)[len(B)+1:]; res[n]={}
    for k,a in cfg.items():
        with tempfile.TemporaryDirectory() as t:
            c=subprocess.run(a+['-o',t+'/x',f]+A,capture_output=True,text=True)
            if c.returncode:
                e=[l.split('error:')[1].strip() for l in c.stderr.splitlines() if 'error:' in l]
                res[n][k]={'exit':'COMPILE_FAIL','diag':(e or [c.stderr[-200:]])[0]}; continue
            try:
                r=subprocess.run([t+'/x'],capture_output=True,text=True,errors='replace',timeout=5,cwd=t)
                res[n][k]={'exit':r.returncode,'stdout':r.stdout}
                m=[l.split('runtime error:')[1].strip() for l in r.stderr.splitlines() if 'runtime error:' in l]
                if m: res[n][k]['sanitizer']=m[0]
            except subprocess.TimeoutExpired: res[n][k]={'exit':'TIMEOUT_5S'}
json.dump(res,open(out,'w'),indent=1,sort_keys=True)
