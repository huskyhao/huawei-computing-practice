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
uint64_t read_sum(const uint64_t*,size_t);
void write_values(uint64_t*,size_t,uint64_t);
void touch_pages(uint64_t*,size_t);
typedef struct {uint64_t wall,cpu;long minor,major,switches;} Phase;
typedef struct {uint64_t wall,cpu;struct rusage usage;} Start;
typedef struct {long rss,anon_huge,kernel_page,mmu_page;} MapInfo;
typedef struct {Phase phase[5];long rss_prepare,rss_read,rss_write;size_t pages;uint64_t sum;int cpu;} Result;
static uint64_t ns(clockid_t c){struct timespec t;assert(clock_gettime(c,&t)==0);return (uint64_t)t.tv_sec*1000000000+(uint64_t)t.tv_nsec;}
static Start start(void){
 Start s;assert(getrusage(RUSAGE_THREAD,&s.usage)==0);s.wall=ns(CLOCK_MONOTONIC_RAW);s.cpu=ns(CLOCK_THREAD_CPUTIME_ID);return s;
}
static Phase end(Start s){
 Phase p;p.cpu=ns(CLOCK_THREAD_CPUTIME_ID)-s.cpu;p.wall=ns(CLOCK_MONOTONIC_RAW)-s.wall;
 struct rusage u;assert(getrusage(RUSAGE_THREAD,&u)==0);p.minor=u.ru_minflt-s.usage.ru_minflt;p.major=u.ru_majflt-s.usage.ru_majflt;p.switches=u.ru_nivcsw-s.usage.ru_nivcsw;return p;
}
static MapInfo map_info(void *ptr,size_t bytes){
 FILE *f=fopen("/proc/self/smaps","r");assert(f);char line[1024];int found=0;MapInfo info={-1,-1,-1,-1};
 unsigned long wanted=(unsigned long)ptr,first,last;
 while(fgets(line,sizeof(line),f)){
  if(sscanf(line,"%lx-%lx",&first,&last)==2){
   if(found)break;
   if(first==wanted){assert(last-first==bytes);found=1;}
  }else if(found){
   if(sscanf(line,"Rss: %ld kB",&info.rss)==1)continue;
   if(sscanf(line,"AnonHugePages: %ld kB",&info.anon_huge)==1)continue;
   if(sscanf(line,"KernelPageSize: %ld kB",&info.kernel_page)==1)continue;
   if(sscanf(line,"MMUPageSize: %ld kB",&info.mmu_page)==1)continue;
  }
 }
 assert(fclose(f)==0);assert(found&&info.rss>=0&&info.anon_huge==0&&info.kernel_page==4&&info.mmu_page==4);return info;
}
static void check_pages(void *a,size_t bytes){
 size_t n=bytes/4096;void **p=malloc(n*sizeof(*p));int *s=malloc(n*sizeof(*s));assert(p&&s);
 for(size_t i=0;i<n;i++)p[i]=(char*)a+i*4096;
 assert(syscall(SYS_move_pages,0,n,p,NULL,s,0)==0);
 for(size_t i=0;i<n;i++)assert(s[i]==0);
 free(p);free(s);
}
static Result run(size_t bytes,int mode){
 Result r={0};size_t n=bytes/8;assert(sched_getcpu()==4);
 Start t=start();void *base=mmap(NULL,bytes+8192,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(base!=MAP_FAILED);
 uint64_t *a=(uint64_t*)((char*)base+4096);assert(mprotect(a,bytes,PROT_READ|PROT_WRITE)==0);
 assert(madvise(a,bytes,MADV_NOHUGEPAGE)==0);r.phase[0]=end(t);
 (void)map_info(a,bytes);
 t=start();
 if(mode==1)assert(madvise(a,bytes,MADV_POPULATE_WRITE)==0);
 if(mode==2)touch_pages(a,n);
 r.phase[1]=end(t);r.rss_prepare=map_info(a,bytes).rss;
 t=start();uint64_t zero=read_sum(a,n);r.phase[2]=end(t);assert(zero==0);r.rss_read=map_info(a,bytes).rss;
 t=start();write_values(a,n,7);r.phase[3]=end(t);r.rss_write=map_info(a,bytes).rss;
 t=start();write_values(a,n,11);r.phase[4]=end(t);
 for(size_t i=0;i<n;i++)assert(a[i]==(uint64_t)i*17+11);
 r.sum=read_sum(a,n);assert(r.sum==(uint64_t)n*(n-1)/2*17+(uint64_t)n*11);
 check_pages(a,bytes);r.pages=bytes/4096;r.cpu=sched_getcpu();assert(r.cpu==4);
 assert(r.rss_write==(long)(bytes/1024));assert(munmap(base,bytes+8192)==0);return r;
}
int main(int argc,char **argv){
 if(argc!=3)return 2;
 unsigned mib=(unsigned)strtoul(argv[1],NULL,10);int mode=!strcmp(argv[2],"lazy")?0:!strcmp(argv[2],"populate_write")?1:!strcmp(argv[2],"page_touch")?2:-1;
 if((mib!=8&&mib!=128)||mode<0)return 2;
 assert(sysconf(_SC_PAGESIZE)==4096);
 /* Warm code/library paths using a separate mapping, never the measured mapping. */
 (void)run(65536,mode);
 Result r=run((size_t)mib*1024*1024,mode);const char *names[]={"map","prepare","read_zero","first_write","second_write"};
 printf("{\"mib\":%u,\"policy\":\"%s\",\"pages\":%zu,\"cpu\":%d,\"node\":0,\"rss_prepare_kib\":%ld,\"rss_read_kib\":%ld,\"rss_write_kib\":%ld,\"anon_huge_kib\":0,\"kernel_page_kib\":4,\"page_checks\":1,\"sum\":%" PRIu64 ",\"correct\":true",
 mib,argv[2],r.pages,r.cpu,r.rss_prepare,r.rss_read,r.rss_write,r.sum);
 for(int i=0;i<5;i++)printf(",\"%s_wall_ns\":%" PRIu64 ",\"%s_cpu_ns\":%" PRIu64 ",\"%s_minor\":%ld,\"%s_major\":%ld,\"%s_switches\":%ld",names[i],r.phase[i].wall,names[i],r.phase[i].cpu,names[i],r.phase[i].minor,names[i],r.phase[i].major,names[i],r.phase[i].switches);
 puts("}");return 0;
}
