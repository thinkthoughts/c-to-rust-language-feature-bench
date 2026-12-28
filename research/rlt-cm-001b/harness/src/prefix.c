/* Independent fingerprint of the first COUNT frozen inputs. Shares no code with driver.c.  usage: prefix FUNCTION COUNT [STREAM...] */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint64_t left,n,s,x,h;
static int eat(uint64_t w){ if(!left) return 0; left--; n++; s+=w; x^=w; h=(h+w+1)*UINT64_C(0x9E3779B97F4A7C15); return 1; }
int main(int c,char**v){ if(c<3) return 2; left=strtoull(v[2],0,10);
  if(!strcmp(v[1],"choose")||!strcmp(v[1],"f1")){ long long top=!strcmp(v[1],"f1")?2147483646LL:2147483647LL; for(long long i=-2147483648LL;i<=top&&eat((uint64_t)i);i++); }
  else if(!strcmp(v[1],"chk")){ int go=1; for(uint32_t a=0;a<65536&&go;a++) for(uint32_t b=0;b<65536&&go;b++) go=eat((uint64_t)((a+32768)&65535)|(uint64_t)((b+32768)&65535)<<16); }
  else { static uint64_t q[1<<16]; for(int i=3;i<c&&left;i++){ FILE*f=fopen(v[i],"rb"); size_t k; if(!f) return 3; while(left&&(k=fread(q,8,1<<16,f))>0) for(size_t j=0;j<k&&eat(q[j]);j++); fclose(f);} }
  printf("{\"count\":%llu,\"sum\":\"%016llx\",\"xor\":\"%016llx\",\"chain\":\"%016llx\"}\n",(unsigned long long)n,(unsigned long long)s,(unsigned long long)x,(unsigned long long)h); return 0; }
