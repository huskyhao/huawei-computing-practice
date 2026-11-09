#define _GNU_SOURCE
#include <assert.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
uint64_t sum_branch(const uint32_t*,size_t);
uint64_t sum_mask(const uint32_t*,size_t);
typedef uint64_t (*Kernel)(const uint32_t*,size_t);
static uint64_t ns(clockid_t c){struct timespec t;assert(clock_gettime(c,&t)==0);return (uint64_t)t.tv_sec*1000000000+(uint64_t)t.tv_nsec;}
static uint64_t random64(uint64_t *s){
 uint64_t z=(*s+=UINT64_C(0x9e3779b97f4a7c15));
 z=(z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);z=(z^(z>>27))*UINT64_C(0x94d049bb133111eb);return z^(z>>31);
}
static void pages(void *a,size_t bytes){
 size_t n=bytes/4096;void **p=malloc(n*sizeof(*p));int *s=malloc(n*sizeof(*s));assert(p&&s);
 for(size_t i=0;i<n;i++)p[i]=(char*)a+i*4096;
 assert(syscall(SYS_move_pages,0,n,p,NULL,s,0)==0);
 for(size_t i=0;i<n;i++)assert(s[i]==0);
 free(p);free(s);
}
static uint64_t passes(Kernel fn,const uint32_t *a,size_t n,uint64_t reps){
 uint64_t total=0;for(uint64_t j=0;j<reps;j++)total+=fn(a,n);return total;
}
int main(int argc,char **argv){
 if(argc!=5)return 2;
 size_t n=strtoull(argv[1],NULL,10);double target=strtod(argv[4],NULL);
 if((n!=4096&&n!=524288)||target<0||target>1)return 2;
 Kernel fn=!strcmp(argv[3],"branch")?sum_branch:!strcmp(argv[3],"mask")?sum_mask:NULL;if(!fn)return 2;
 assert(sched_getcpu()==4 && sysconf(_SC_PAGESIZE)==4096);
 size_t bytes=n*4;uint32_t *a=mmap(NULL,bytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(a!=MAP_FAILED);
 assert(madvise(a,bytes,MADV_NOHUGEPAGE)==0);
 size_t h=n/2;
 if(!strcmp(argv[2],"half")||!strcmp(argv[2],"shuffle")){
  for(size_t i=0;i<h;i++){a[i]=(uint32_t)((i+1)*2+1);a[h+i]=(uint32_t)((i+1)*2);}
 }else if(!strcmp(argv[2],"alternating")){
  for(size_t i=0;i<h;i++){a[2*i]=(uint32_t)((i+1)*2+1);a[2*i+1]=(uint32_t)((i+1)*2);}
 }else if(!strcmp(argv[2],"blocks32")){
  for(size_t i=0;i<h;i++){size_t block=i/32,j=i%32;a[block*64+j]=(uint32_t)((i+1)*2+1);a[block*64+32+j]=(uint32_t)((i+1)*2);}
 }else return 2;
 if(!strcmp(argv[2],"shuffle")){
  uint64_t seed=1108;for(size_t i=n-1;i>0;i--){size_t j=random64(&seed)%(i+1);uint32_t v=a[i];a[i]=a[j];a[j]=v;}
 }
 uint64_t expected=(uint64_t)h*(h+1)/2,ones=0,reference=0;
 for(size_t i=0;i<n;i++){ones+=a[i]&1U;if(a[i]&1U)reference+=a[i]>>1;}
 assert(ones==h&&reference==expected&&sum_branch(a,n)==expected&&sum_mask(a,n)==expected);
 pages(a,bytes);uint64_t reps=1;
 if(target>0){
  for(int j=0;j<8;j++)assert(fn(a,n)==expected);
  for(;;){
   uint64_t t=ns(CLOCK_MONOTONIC_RAW),v=passes(fn,a,n,reps);uint64_t elapsed=ns(CLOCK_MONOTONIC_RAW)-t;assert(v==expected*reps);
   if(elapsed>=target*1e9||reps>=(UINT64_C(1)<<24))break;
   reps*=2;
  }
 }
 struct rusage before,after;assert(getrusage(RUSAGE_THREAD,&before)==0);int cpu0=sched_getcpu();
 uint64_t t=ns(CLOCK_MONOTONIC_RAW),c=ns(CLOCK_THREAD_CPUTIME_ID),answer=passes(fn,a,n,reps);
 uint64_t cpu_ns=ns(CLOCK_THREAD_CPUTIME_ID)-c,elapsed=ns(CLOCK_MONOTONIC_RAW)-t;int cpu1=sched_getcpu();
 assert(getrusage(RUSAGE_THREAD,&after)==0);
 assert(answer==expected*reps&&cpu0==4&&cpu1==4);pages(a,bytes);
 printf("{\"n\":%zu,\"pattern\":\"%s\",\"kernel\":\"%s\",\"passes\":%" PRIu64 ",\"elements\":%" PRIu64 ",\"elapsed_ns\":%" PRIu64 ",\"cpu_ns\":%" PRIu64 ",\"answer\":%" PRIu64 ",\"expected\":%" PRIu64 ",\"ones\":%" PRIu64 ",\"cpu_start\":%d,\"cpu_end\":%d,\"numa_node\":0,\"page_checks\":2,\"minor_faults\":%ld,\"major_faults\":%ld,\"involuntary_switches\":%ld,\"correct\":true}\n",
 n,argv[2],argv[3],reps,(uint64_t)n*reps,elapsed,cpu_ns,answer,expected*reps,ones,cpu0,cpu1,after.ru_minflt-before.ru_minflt,after.ru_majflt-before.ru_majflt,after.ru_nivcsw-before.ru_nivcsw);
 assert(munmap(a,bytes)==0);return 0;
}
