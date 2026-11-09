#include <stddef.h>
#include <stdint.h>
__attribute__((noinline)) uint64_t sum_branch(const uint32_t *a,size_t n){
 uint64_t sum=0;
 for(size_t i=0;i<n;i++)if(a[i]&1U)sum+=a[i]>>1;
 return sum;
}
__attribute__((noinline)) uint64_t sum_mask(const uint32_t *a,size_t n){
 uint64_t sum=0;
 for(size_t i=0;i<n;i++){uint32_t v=a[i];sum+=(uint64_t)(v>>1)&(UINT64_C(0)-(v&1U));}
 return sum;
}
