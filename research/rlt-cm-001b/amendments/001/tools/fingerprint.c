/* Expected input fingerprints. Hand-written; contains no subject code.
   usage: fingerprint choose|f1|chk   or   fingerprint pair|i64 FILE...   (files read in order) */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static uint64_t n,s,x,h=0;
static inline void eat(uint64_t w){ n++; s+=w; x^=w; h=(h+w+1)*0x9E3779B97F4A7C15ull; }
int main(int c,char**v){
  if(c<2) return 2;
  if(!strcmp(v[1],"choose")||!strcmp(v[1],"f1")){ int64_t hi=v[1][0]=='f'?INT32_MAX-1:INT32_MAX; for(int64_t i=INT32_MIN;i<=hi;i++) eat((uint64_t)i); }
  else if(!strcmp(v[1],"chk")){ for(int a=-32768;a<32768;a++) for(int e=-32768;e<32768;e++) eat((uint64_t)(uint16_t)a|(uint64_t)(uint16_t)e<<16); }
  else for(int i=2;i<c;i++){ FILE*f=fopen(v[i],"rb"); uint64_t w; if(!f) return 3; while(fread(&w,8,1,f)==1) eat(w); fclose(f); }
  printf("{\"count\":%llu,\"sum\":\"%016llx\",\"xor\":\"%016llx\",\"chain\":\"%016llx\"}\n",(unsigned long long)n,(unsigned long long)s,(unsigned long long)x,(unsigned long long)h); return 0; }
