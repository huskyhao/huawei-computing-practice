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
static uint64_t clock_ns(clockid_t clock){struct timespec t;assert(clock_gettime(clock,&t)==0);return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
static void verify_pages(void *nodes,size_t bytes,int wanted){
 size_t count=bytes/4096;void **pages=malloc(count*sizeof(*pages));int *status=malloc(count*sizeof(*status));
 assert(pages && status);
 for(size_t i=0;i<count;i++)pages[i]=(char*)nodes+i*4096;
 long rc=syscall(SYS_move_pages,0,count,pages,NULL,status,0);
 if(rc<0){perror("move_pages query");exit(3);}
 for(size_t i=0;i<count;i++)if(status[i]!=wanted){fprintf(stderr,"page %zu on %d, expected %d\n",i,status[i],wanted);exit(4);}
 free(status);free(pages);
}

__attribute__((noinline)) static void read_contiguous(const uint32_t *restrict a,uint32_t *restrict b,size_t n){
 for(size_t i=0;i<n;i++)for(size_t j=0;j<n;j++)b[j*n+i]=a[i*n+j];
}
__attribute__((noinline)) static void write_contiguous(const uint32_t *restrict a,uint32_t *restrict b,size_t n){
 for(size_t j=0;j<n;j++)for(size_t i=0;i<n;i++)b[j*n+i]=a[i*n+j];
}
__attribute__((noinline)) static void tile16(const uint32_t *restrict a,uint32_t *restrict b,size_t n){
 for(size_t ii=0;ii<n;ii+=16)for(size_t jj=0;jj<n;jj+=16)for(size_t i=ii;i<ii+16;i++)for(size_t j=jj;j<jj+16;j++)b[j*n+i]=a[i*n+j];
}
__attribute__((noinline)) static void tile32(const uint32_t *restrict a,uint32_t *restrict b,size_t n){
 for(size_t ii=0;ii<n;ii+=32)for(size_t jj=0;jj<n;jj+=32)for(size_t i=ii;i<ii+32;i++)for(size_t j=jj;j<jj+32;j++)b[j*n+i]=a[i*n+j];
}
__attribute__((noinline)) static void tile64(const uint32_t *restrict a,uint32_t *restrict b,size_t n){
 for(size_t ii=0;ii<n;ii+=64)for(size_t jj=0;jj<n;jj+=64)for(size_t i=ii;i<ii+64;i++)for(size_t j=jj;j<jj+64;j++)b[j*n+i]=a[i*n+j];
}

static void validate(const uint32_t *a,const uint32_t *b,size_t n){
 for(size_t j=0;j<n;j++)for(size_t i=0;i<n;i++)assert(b[j*n+i]==a[i*n+j]);
}
int main(int argc,char **argv){
 if(argc!=4)return 2;
 size_t n=strtoul(argv[1],NULL,10);double target=strtod(argv[3],NULL);
 if(n<64 || n>4096 || n%64 || target<0.001 || target>1)return 2;
 void (*fn)(const uint32_t*,uint32_t*,size_t)=NULL;
 if(!strcmp(argv[2],"read_contiguous"))fn=read_contiguous;
 if(!strcmp(argv[2],"write_contiguous"))fn=write_contiguous;
 if(!strcmp(argv[2],"tile16"))fn=tile16;
 if(!strcmp(argv[2],"tile32"))fn=tile32;
 if(!strcmp(argv[2],"tile64"))fn=tile64;
 if(!fn)return 2;
 size_t cells=n*n,bytes=cells*4,total=bytes*2;
 uint32_t *a=mmap(NULL,total,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 assert(a!=MAP_FAILED && sysconf(_SC_PAGESIZE)==4096);assert(madvise(a,total,MADV_NOHUGEPAGE)==0);
 uint32_t *b=a+cells;
 for(size_t i=0;i<cells;i++)a[i]=(uint32_t)i*UINT32_C(2654435761);
 memset(b,165,bytes);fn(a,b,n);validate(a,b,n);verify_pages(a,total,0);
 uint64_t passes=1;
 for(;;){
  uint64_t t=clock_ns(CLOCK_MONOTONIC_RAW);
  for(uint64_t r=0;r<passes;r++)fn(a,b,n);
  uint64_t elapsed=clock_ns(CLOCK_MONOTONIC_RAW)-t;
  if(elapsed>=(uint64_t)(target*1e9) || passes>=4096)break;
  passes*=2;
 }
 struct rusage before,after;assert(getrusage(RUSAGE_SELF,&before)==0);
 int cpu0=sched_getcpu();uint64_t w0=clock_ns(CLOCK_MONOTONIC_RAW),c0=clock_ns(CLOCK_THREAD_CPUTIME_ID);
 for(uint64_t r=0;r<passes;r++)fn(a,b,n);
 uint64_t cpu_ns=clock_ns(CLOCK_THREAD_CPUTIME_ID)-c0,wall_ns=clock_ns(CLOCK_MONOTONIC_RAW)-w0;
 int cpu1=sched_getcpu();assert(getrusage(RUSAGE_SELF,&after)==0);
 assert(cpu0==4 && cpu1==4 && cpu_ns<=wall_ns);
 validate(a,b,n);verify_pages(a,total,0);
 uint64_t elements=(uint64_t)cells*passes;
 printf("{\"n\":%zu,\"policy\":\"%s\",\"passes\":%" PRIu64 ",\"elements\":%" PRIu64 ",\"wall_ns\":%" PRIu64 ",\"cpu_ns\":%" PRIu64
 ",\"cpu_before\":%d,\"cpu_after\":%d,\"major_faults\":%ld,\"minor_faults\":%ld,\"involuntary_switches\":%ld,\"pages_per_check\":%zu,\"page_checks\":2,\"numa_node\":0,\"correct\":true}\n",
 n,argv[2],passes,elements,wall_ns,cpu_ns,cpu0,cpu1,after.ru_majflt-before.ru_majflt,after.ru_minflt-before.ru_minflt,after.ru_nivcsw-before.ru_nivcsw,total/4096);
 munmap(a,total);return 0;
}
