#include <stddef.h>
#include <stdint.h>
__attribute__((noinline)) uint64_t read_sum(const uint64_t *a,size_t n){
 uint64_t sum=0;for(size_t i=0;i<n;i++)sum+=a[i];return sum;
}
__attribute__((noinline)) void write_values(uint64_t *a,size_t n,uint64_t seed){
 for(size_t i=0;i<n;i++)a[i]=(uint64_t)i*17+seed;
}
__attribute__((noinline)) void touch_pages(uint64_t *a,size_t n){
 for(size_t i=0;i<n;i+=512)a[i]=0;
}
