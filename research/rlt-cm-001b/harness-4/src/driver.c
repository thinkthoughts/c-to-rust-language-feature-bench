/* Trusted comparison loop. One candidate against the C1 reference, over the registered inputs in the registered order.
   usage: driver PROGRESS_FILE NONCE full FUNCTION CAP SKIP DUP SWAP LIMIT [STREAM...]   (SKIP, DUP, SWAP, LIMIT: -1 = off)
          driver PROGRESS_FILE NONCE one A B
   The progress file must not exist yet, and the caller's nonce is written into it, so an old record cannot pass for a new one.
   At the first divergence the fingerprint so far is stored, so the position of a counterexample can be checked even if the run stops early.
   The progress file is a shared memory record, so counts survive a timeout or a crash. Exit status never decides a verdict. */
#include <fcntl.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
typedef int64_t i64; typedef uint64_t u64;
long long ref_call(long long,long long);
#ifdef CAND_C
long long cand_call(long long,long long);
static inline i64 cand(i64 a,i64 b,int32_t*p){ (void)p; return cand_call(a,b); }
static void init(void){}
#else
int64_t rlt_cand(int64_t,int64_t,int32_t*); void rlt_init(void);
static inline i64 cand(i64 a,i64 b,int32_t*p){ return rlt_cand(a,b,p); }
static void init(void){ rlt_init(); }
#endif
struct div { u64 index; i64 a,b,c,r; u64 panic; };
struct rec { volatile u64 n; u64 finished,capped,divergent,panics,sum,xor_,chain,nonce,fsum,fxor,fchain; struct div first[16]; };
static struct rec*R; static u64 S,X,H,cap; enum kind { W64,PAIR,SHORTS }; static enum kind K;
static inline u64 word(i64 a,i64 b){ return K==W64?(u64)a:K==PAIR?((u64)(uint32_t)a|(u64)(uint32_t)b<<32):((u64)(uint16_t)a|(u64)(uint16_t)b<<16); }
static void done(int capped){ R->sum=S; R->xor_=X; R->chain=H; R->capped=capped; R->finished=1; msync(R,sizeof *R,MS_SYNC); _exit(0); }
static __attribute__((noinline)) void diverged(u64 i,i64 a,i64 b,i64 c,i64 r,int32_t p){
  if(!R->divergent){ R->fsum=S; R->fxor=X; R->fchain=H; }
  if(R->divergent<16) R->first[R->divergent]=(struct div){i,a,b,c,p?0:r,(u64)(p!=0)};
  R->divergent++; R->panics+=(p!=0); }
static inline void step(i64 a,i64 b){          /* fingerprint, call and count use the same two values */
  int32_t p=0; u64 w=word(a,b); S+=w; X^=w; H=(H+w+1)*0x9E3779B97F4A7C15ull;
  i64 c=ref_call(a,b), r=cand(a,b,&p);
  if(__builtin_expect(p||c!=r,0)) diverged(R->n,a,b,c,r,p);
  R->n++; if(__builtin_expect(R->divergent>=cap,0)) done(1); }
struct in { i64 a,b; };
int main(int c,char**v){
  if(c<6) return 64;
  int fd=open(v[1],O_RDWR|O_CREAT|O_EXCL,0600); if(fd<0||ftruncate(fd,sizeof(struct rec))) return 65;
  R=mmap(0,sizeof *R,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0); if(R==MAP_FAILED) return 66;
  R->nonce=strtoull(v[2],0,10);
  init();
  if(!strcmp(v[3],"one")){ cap=~0ull; i64 a=strtoll(v[4],0,10),b=strtoll(v[5],0,10); int32_t p=0;
    i64 x=ref_call(a,b),y=cand(a,b,&p); R->first[0]=(struct div){0,a,b,x,p?0:y,(u64)(p!=0)}; R->n=1; R->divergent=(p||x!=y); done(0); }
  if(c<10) return 64;
  const char*f=v[4]; cap=strtoull(v[5],0,10); i64 skip=atoll(v[6]),dup=atoll(v[7]),swap=atoll(v[8]),limit=atoll(v[9]);
  K=!strcmp(f,"hmix")?PAIR:!strcmp(f,"chk")?SHORTS:W64;
  if(!strcmp(f,"choose")||!strcmp(f,"f1")){
    if(limit>=0){ for(i64 i=0;i<limit;i++) step(i,0); done(0); }                       /* K05 only: x = 0 .. LIMIT-1 */
    i64 hi=*f=='f'?INT32_MAX-1:INT32_MAX; for(i64 i=INT32_MIN;i<=hi;i++) step(i,0); done(0); }
  if(K==SHORTS){ for(int a=-32768;a<32768;a++) for(int b=-32768;b<32768;b++) step(a,b); done(0); }
  u64 g=0; struct in held={0,0},prev={0,0}; int have=0;
  for(int k=10;k<c;k++){ struct stat st; int q=open(v[k],O_RDONLY); if(q<0||fstat(q,&st)||st.st_size%8) return 67;
    const char*m=mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,q,0); if(m==MAP_FAILED) return 68;
    for(u64 i=0;i<(u64)st.st_size/8;i++,g++){ struct in z;
      if(K==PAIR){ int32_t t[2]; memcpy(t,m+8*i,8); z.a=t[0]; z.b=t[1]; } else { memcpy(&z.a,m+8*i,8); z.b=0; }
      if((i64)g==skip) continue;                       /* K06: one comparison missing */
      if((i64)g==dup){ step(prev.a,prev.b); continue; } /* K06b: input skipped, previous one repeated, same count */
      if((i64)g==swap){ held=z; have=1; continue; }    /* order fault: two neighbours exchanged */
      step(z.a,z.b); prev=z; if(have){ step(held.a,held.b); have=0; } }
    munmap((void*)m,st.st_size); close(q); }
  done(0); }
