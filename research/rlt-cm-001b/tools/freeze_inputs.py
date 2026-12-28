"""Deterministic input specification. Runs no C or Rust.
usage: python3 -I freeze_inputs.py [OUTDIR_FOR_STREAMS] > inputs.json"""
import json,hashlib,sys,os
import numpy as np
U=np.uint64; GAMMA=0x9E3779B97F4A7C15; M=2**64
SEED={'hmix':0x524C542D434D0001,'cb0':0x524C542D434D0002,'cb1':0x524C542D434D0003}
def draw(seed,k0,n):   # SplitMix64 outputs k0 .. k0+n-1 (counter form)
    k=np.arange(k0+1,k0+n+1,dtype=U)
    with np.errstate(over='ignore'):
        z=U(seed)+k*U(GAMMA); z=(z^(z>>U(30)))*U(0xBF58476D1CE4E5B9); z=(z^(z>>U(27)))*U(0x94D049BB133111EB)
    return z^(z>>U(31))
def pats(w):
    s={0}
    for k in range(w):
        for d in(-1,0,1): s.add((2**k+d)%2**w)
    s|={~z%2**w for z in s}
    return s
sg=lambda z,w: z-2**w if z>=2**(w-1) else z
IM=2**31-1; LIM=(2**63-1)//3
low=lambda z: sg(z%2**32,32)
dom={'cb0':lambda x: low(x^0x13579)<=IM-7,'cb1':lambda x: -LIM<=x<=LIM and low(3*x)>=-2**31+11}
def npdom(n,x):
    if n=='cb0': return (x^np.int64(0x13579)).astype(np.int32)<=IM-7
    ok=(x<=LIM)&(x>=-LIM)
    with np.errstate(over='ignore'): return ok&((x*np.int64(3)).astype(np.int32)>=-2**31+11)
HI=[0,1,-1,2**30,-2**30,2**31-1,-2**31,12345]
out={}; S=2**24
# hmix: full grid over 256 values of each argument
p=sorted(sg(z,32) for z in pats(32)); k=0; have=set(p)
extra=[]
while len(have)<256:
    c=sg(int(draw(SEED['hmix']^0xFFFF,k,1)[0])%2**32,32); k+=1
    if c not in have: have.add(c); extra.append(c)
g=sorted(have); grid=np.array([(a,b) for a in g for b in g],dtype='<i4'); r=draw(SEED['hmix'],0,S)
rnd=np.stack([(r&U(0xFFFFFFFF)).astype(np.uint32).astype(np.int32),(r>>U(32)).astype(np.uint32).astype(np.int32)],1).astype('<i4')
def rec(n,B,X,scanned):
    if len(sys.argv)>1: B.tofile(f'{sys.argv[1]}/{n}.boundary.bin'); X.tofile(f'{sys.argv[1]}/{n}.sample.bin')
    al=np.concatenate([B,X]); dis=len(np.unique(al.astype('<i8') if al.ndim==1 else al.astype('<i4').copy().view('<i8').ravel()))
    out[n]=dict(kind='sampled',boundary_count=len(B),sample_count=len(X),comparisons=len(al),distinct_inputs=dis,seed=hex(SEED[n]),draws_scanned=scanned,
      boundary_sha256=hashlib.sha256(B.tobytes()).hexdigest(),sample_sha256=hashlib.sha256(X.tobytes()).hexdigest(),first_sample=np.asarray(X[:3]).tolist(),encoding='little-endian i32 pairs (a,b)' if B.ndim==2 else 'little-endian i64')
rec('hmix',grid,rnd,S)
for n in('cb0','cb1'):
    s={sg(z,64) for z in pats(64)}
    if n=='cb0':
        for h in HI:
            for d in list(range(IM-16,IM+1))+list(range(-2**31,-2**31+17)): s.add(sg(((h%2**32)<<32|(d%2**32))^0x13579,64))
    else:
        inv=pow(3,-1,2**32)
        s|={z+d for z in(LIM,-LIM) for d in range(-16,17)}
        for h in HI:
            for d in list(range(IM-16,IM+1))+list(range(-2**31,-2**31+32)): s.add(sg((h%2**32)<<32|((d*inv)%2**32),64))
            for c in(2**31//3,2**32//3,2*(2**31)//3):
                for d in range(-16,17): s.add(sg((h%2**32)<<32|((c+d)%2**32),64))
    s=sorted(z for z in s if -2**63<=z<2**63 and dom[n](z)); B=np.array(s,dtype='<i8')
    got=[];c=0;i=0
    while c<S:
        r=draw(SEED[n],2*i*(2**20),2**21); x=r[0::2].astype(np.int64)>>(r[1::2]%U(64)).astype(np.int64)   # log-uniform magnitude
        x=x[npdom(n,x)]; got.append(x); c+=len(x); i+=1
    X=np.concatenate(got)[:S].astype('<i8'); rec(n,B,X,i*2**20)
for n,c,o in(('choose',2**32,'x = INT_MIN .. INT_MAX ascending'),('f1',2**32-1,'x = INT_MIN .. INT_MAX-1 ascending'),('chk',2**32,'v ascending, then e ascending')):
    out[n]=dict(kind='exhaustive',comparisons=c,distinct_inputs=c,order=o)
print(json.dumps(out,indent=1))
