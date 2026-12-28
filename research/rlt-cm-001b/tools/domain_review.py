"""Second derivation of the C-defined domains, from the operation list in Clang's AST.
Encodes only the C semantics (LP64, two's complement, modulo narrowing) and asks Z3 whether the registered
domain predicate is exactly the absence of signed overflow. Also counts each domain exactly.
usage: python3 domain_review.py > domain_review.json"""
import json
from z3 import *
out={}
def equiv(name,pred,safe,*vs):
    s=Solver(); s.set('timeout',600000); s.add(pred!=safe); r=str(s.check())
    out[name]={'query':'exists input where registered_domain != no_signed_overflow','result':r,'equivalent':r=='unsat'}
I=lambda v: BitVecVal(v,32); L=lambda v: BitVecVal(v,64)
INT_MAX=2**31-1; INT_MIN=-2**31; LONG_MAX=2**63-1; LONG_MIN=-2**63
x=BitVec('x',32); a=BitVec('a',32); b=BitVec('b',32); q=BitVec('q',64); v=BitVec('v',16); e=BitVec('e',16)
add_ok=lambda p,r: And(BVAddNoOverflow(p,r,True),BVAddNoUnderflow(p,r))
sub_ok=lambda p,r: And(BVSubNoOverflow(p,r),BVSubNoUnderflow(p,r,True))
mul_ok=lambda p,r: And(BVMulNoOverflow(p,r,True),BVMulNoUnderflow(p,r))
# operations that can overflow, per function (unsigned arithmetic, ^, &, ==, >> on unsigned are always defined)
equiv('choose',BoolVal(True),BoolVal(True)); equiv('chk',BoolVal(True),BoolVal(True)); equiv('hmix',BoolVal(True),BoolVal(True))
equiv('f1',x!=I(INT_MAX),add_ok(x,I(1)))
y=Extract(31,0,q^L(0x13579)); equiv('cb0',y<=I(INT_MAX-7),add_ok(y,I(7)))
LIM=LONG_MAX//3
# long product in range, written as |x| <= floor(LONG_MAX/3); then (int) narrowing; then - 11
wide=SignExt(64,q)*BitVecVal(3,128); inlong=And(wide<=BitVecVal(LONG_MAX,128),wide>=BitVecVal(LONG_MIN,128))
z=Extract(31,0,q*L(3)); dom=And(q<=L(LIM),q>=L(-LIM),z>=I(INT_MIN+11))
equiv('cb1',dom,And(inlong,sub_ok(z,I(11))))
# exact sizes
N={'choose':2**32,'chk':2**32,'hmix':2**64,'f1':2**32-1,'cb0':2**64-7*2**32}
inv3=pow(3,-1,2**32); lo,hi=-LIM,LIM
bad=0
for r in range(11):                       # (int)(3x) in {INT_MIN .. INT_MIN+10}: one residue of x mod 2^32 each
    c=((2**31+r)*inv3)%2**32
    bad+=(hi-c)//2**32-(lo-1-c)//2**32
N['cb1']=(hi-lo+1)-bad
for k in out: out[k]['domain_size']=N[k]
out['cb1']['x_min'],out['cb1']['x_max'],out['cb1']['excluded_inside_range']=lo,hi,bad
out['_meta']={'z3':get_version_string(),'trivial':['choose','chk','hmix'],'scope':'C domain predicate only; states nothing about any Rust program'}
print(json.dumps(out,indent=1))
