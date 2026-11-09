#include <assert.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
uint64_t read_sum(const uint64_t*,size_t);
void write_values(uint64_t*,size_t,uint64_t);
void touch_pages(uint64_t*,size_t);
int main(void){
 const size_t n=4097;uint64_t *a=calloc(n,sizeof(*a));assert(a&&read_sum(a,n)==0);
 for(uint64_t seed=7;seed<=11;seed+=4){
  write_values(a,n,seed);
  for(size_t i=0;i<n;i++)assert(a[i]==(uint64_t)i*17+seed);
  assert(read_sum(a,n)==(uint64_t)n*(n-1)/2*17+(uint64_t)n*seed);
  touch_pages(a,n);uint64_t expected=0;
  for(size_t i=0;i<n;i++){uint64_t value=i%512==0?0:(uint64_t)i*17+seed;assert(a[i]==value);expected+=value;}
  assert(read_sum(a,n)==expected);
 }
 free(a);puts("PASS: zero read, full writes with seeds 7/11, page touch, sums and non-page-multiple tail under UBSan.");return 0;
}
