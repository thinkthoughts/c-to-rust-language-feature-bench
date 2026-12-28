"""Input coverage of the frozen streams, with expected consumption fingerprints. No C or Rust subject is used.
usage: python3 coverage.py > coverage.json   (needs gcc for the hand-written fingerprint tool)"""
import json,os,subprocess,sys,tempfile
import numpy as np
t=os.path.dirname(os.path.abspath(__file__)); base=os.path.normpath(t+'/../../..')
I=json.load(open(base+'/frozen/inputs.json')); D=json.load(open(base+'/frozen/domain_review.json')); out={}
M=2**64
def bl(v):   # bit length of |v| for int64, exact
    a=np.where(v<0,(-(v+1)).astype(np.uint64)+np.uint64(1),v.astype(np.uint64)); r=np.zeros(len(v),np.int64)
    for k in range(64): r+=(a>=(np.uint64(1)<<np.uint64(k)))
    return r
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['gcc','-O2','-o',d+'/fp',t+'/fingerprint.c'],check=True)
    subprocess.run([sys.executable,'-I',base+'/tools/freeze_inputs.py',d],check=True,capture_output=True)
    fp=lambda *a: json.loads(subprocess.run([d+'/fp',*a],check=True,capture_output=True,text=True).stdout)
    for n in('hmix','cb0','cb1'):
        f=[f'{d}/{n}.{p}.bin' for p in('boundary','sample')]; e=fp('i64',*f); w=np.concatenate([np.fromfile(p,'<u8') for p in f])
        assert e['count']==len(w)==I[n]['comparisons'] and int(e['sum'],16)==int(w.sum(dtype=np.uint64)) and int(e['xor'],16)==int(np.bitwise_xor.reduce(w))
        o=dict(tested='sample',domain_size=D[n]['domain_size'],comparisons=len(w),distinct_inputs=I[n]['distinct_inputs'],repeated=len(w)-I[n]['distinct_inputs'],
          distinct_fraction_of_domain=f"{I[n]['distinct_inputs']/D[n]['domain_size']:.3e}",fingerprint=e)
        def strata(v):
            u=np.unique(v); b=bl(u); return {s:{str(k):int(c) for k,c in enumerate(np.bincount(b[m],minlength=1)) if c} for s,m in(('negative',u<0),('nonnegative',u>=0))}
        if n=='hmix':
            p=w.view('<i4').reshape(-1,2).astype(np.int64); o['distinct_values_by_sign_and_bit_length']={'a':strata(p[:,0]),'b':strata(p[:,1])}; o['distinct_a'],o['distinct_b']=(int(len(np.unique(p[:,i]))) for i in(0,1))
        else:
            v=w.view('<i8'); o['distinct_values_by_sign_and_bit_length']=strata(v); o['distinct_low_32_bit_values']=int(len(np.unique(v.astype('<i4')))); o['low_32_bit_values_possible']=2**32
        out[n]=o
    for n,a,b in(('choose',-2**31,2**31-1),('f1',-2**31,2**31-2),('chk',None,None)):
        e=fp(n); c=I[n]['comparisons']
        if a is not None: s=(a+b)*(b-a+1)//2%M                      # closed form
        else: s=(65535*65536//2*65536*(1+65536))%M
        assert e['count']==c==D[n]['domain_size'] and int(e['sum'],16)==s
        out[n]=dict(tested='whole domain',domain_size=c,comparisons=c,distinct_inputs=c,repeated=0,distinct_fraction_of_domain='1',fingerprint=e)
out['_word_encoding']={'choose, f1, cb0, cb1':'argument sign-extended to 64 bits','hmix':'a in the low 32 bits, b in the high 32','chk':'v in bits 0-15, e in bits 16-31',
 'chain':'h starts at 0; for each word w: h = (h + w + 1) * 0x9E3779B97F4A7C15 mod 2^64; sensitive to order'}
print(json.dumps(out,indent=1))
