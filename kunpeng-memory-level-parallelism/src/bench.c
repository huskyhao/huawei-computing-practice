#define _GNU_SOURCE
#include <assert.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
typedef struct {uint32_t next;unsigned char pad[124];} Node;
_Static_assert(sizeof(Node)==128,"Node size");
static uint64_t random64(uint64_t *s){
 uint64_t z=(*s+=UINT64_C(0x9e3779b97f4a7c15));
 z=(z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);
 z=(z^(z>>27))*UINT64_C(0x94d049bb133111eb);return z^(z>>31);
}
static uint64_t ns(void){
 struct timespec t;assert(clock_gettime(CLOCK_MONOTONIC_RAW,&t)==0);
 return (uint64_t)t.tv_sec*1000000000ULL+(uint64_t)t.tv_nsec;
}
static void verify_pages(Node *nodes,size_t bytes,int wanted){
 size_t count=bytes/4096;void **pages=malloc(count*sizeof(*pages));int *status=malloc(count*sizeof(*status));
 assert(pages && status);
 for(size_t i=0;i<count;i++)pages[i]=(char*)nodes+i*4096;
 long rc=syscall(SYS_move_pages,0,count,pages,NULL,status,0);
 if(rc<0){perror("move_pages query");exit(3);}
 for(size_t i=0;i<count;i++)if(status[i]!=wanted){fprintf(stderr,"page %zu on %d, expected %d\n",i,status[i],wanted);exit(4);}
 free(status);free(pages);
}
__attribute__((noinline)) static uint64_t chase1(const Node *nodes,const uint32_t *heads,uint64_t steps){
 uint32_t p0=heads[0];
 for(uint64_t j=0;j<steps;j++){
  p0=nodes[p0].next;
 }
 return ((uint64_t)p0*1ULL);
}

__attribute__((noinline)) static uint64_t chase2(const Node *nodes,const uint32_t *heads,uint64_t steps){
 uint32_t p0=heads[0];
 uint32_t p1=heads[1];
 for(uint64_t j=0;j<steps;j++){
  p0=nodes[p0].next;
  p1=nodes[p1].next;
 }
 return ((uint64_t)p0*1ULL) + ((uint64_t)p1*2ULL);
}

__attribute__((noinline)) static uint64_t chase4(const Node *nodes,const uint32_t *heads,uint64_t steps){
 uint32_t p0=heads[0];
 uint32_t p1=heads[1];
 uint32_t p2=heads[2];
 uint32_t p3=heads[3];
 for(uint64_t j=0;j<steps;j++){
  p0=nodes[p0].next;
  p1=nodes[p1].next;
  p2=nodes[p2].next;
  p3=nodes[p3].next;
 }
 return ((uint64_t)p0*1ULL) + ((uint64_t)p1*2ULL) + ((uint64_t)p2*3ULL) + ((uint64_t)p3*4ULL);
}

__attribute__((noinline)) static uint64_t chase8(const Node *nodes,const uint32_t *heads,uint64_t steps){
 uint32_t p0=heads[0];
 uint32_t p1=heads[1];
 uint32_t p2=heads[2];
 uint32_t p3=heads[3];
 uint32_t p4=heads[4];
 uint32_t p5=heads[5];
 uint32_t p6=heads[6];
 uint32_t p7=heads[7];
 for(uint64_t j=0;j<steps;j++){
  p0=nodes[p0].next;
  p1=nodes[p1].next;
  p2=nodes[p2].next;
  p3=nodes[p3].next;
  p4=nodes[p4].next;
  p5=nodes[p5].next;
  p6=nodes[p6].next;
  p7=nodes[p7].next;
 }
 return ((uint64_t)p0*1ULL) + ((uint64_t)p1*2ULL) + ((uint64_t)p2*3ULL) + ((uint64_t)p3*4ULL) + ((uint64_t)p4*5ULL) + ((uint64_t)p5*6ULL) + ((uint64_t)p6*7ULL) + ((uint64_t)p7*8ULL);
}

__attribute__((noinline)) static uint64_t chase16(const Node *nodes,const uint32_t *heads,uint64_t steps){
 uint32_t p0=heads[0];
 uint32_t p1=heads[1];
 uint32_t p2=heads[2];
 uint32_t p3=heads[3];
 uint32_t p4=heads[4];
 uint32_t p5=heads[5];
 uint32_t p6=heads[6];
 uint32_t p7=heads[7];
 uint32_t p8=heads[8];
 uint32_t p9=heads[9];
 uint32_t p10=heads[10];
 uint32_t p11=heads[11];
 uint32_t p12=heads[12];
 uint32_t p13=heads[13];
 uint32_t p14=heads[14];
 uint32_t p15=heads[15];
 for(uint64_t j=0;j<steps;j++){
  p0=nodes[p0].next;
  p1=nodes[p1].next;
  p2=nodes[p2].next;
  p3=nodes[p3].next;
  p4=nodes[p4].next;
  p5=nodes[p5].next;
  p6=nodes[p6].next;
  p7=nodes[p7].next;
  p8=nodes[p8].next;
  p9=nodes[p9].next;
  p10=nodes[p10].next;
  p11=nodes[p11].next;
  p12=nodes[p12].next;
  p13=nodes[p13].next;
  p14=nodes[p14].next;
  p15=nodes[p15].next;
 }
 return ((uint64_t)p0*1ULL) + ((uint64_t)p1*2ULL) + ((uint64_t)p2*3ULL) + ((uint64_t)p3*4ULL) + ((uint64_t)p4*5ULL) + ((uint64_t)p5*6ULL) + ((uint64_t)p6*7ULL) + ((uint64_t)p7*8ULL) + ((uint64_t)p8*9ULL) + ((uint64_t)p9*10ULL) + ((uint64_t)p10*11ULL) + ((uint64_t)p11*12ULL) + ((uint64_t)p12*13ULL) + ((uint64_t)p13*14ULL) + ((uint64_t)p14*15ULL) + ((uint64_t)p15*16ULL);
}

int main(int argc,char **argv){
 if(argc!=4){fprintf(stderr,"usage: bench MiB chains target_seconds\n");return 2;}
 unsigned mib=(unsigned)strtoul(argv[1],NULL,10),k=(unsigned)strtoul(argv[2],NULL,10);double target=strtod(argv[3],NULL);
 if(!mib || mib>256 || target<0.001 || target>2)return 2;
 if(k!=1 && k!=2 && k!=4 && k!=8 && k!=16)return 2;
 size_t bytes=(size_t)mib*1024*1024,n=bytes/sizeof(Node),length=n/k;
 Node *nodes=mmap(NULL,bytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 assert(nodes!=MAP_FAILED && sysconf(_SC_PAGESIZE)==4096);
 assert(madvise(nodes,bytes,MADV_NOHUGEPAGE)==0);
 uint32_t *order=malloc(n*sizeof(*order)),heads[16];assert(order);
 uint64_t seed=731;
 for(size_t i=0;i<n;i++)order[i]=(uint32_t)i;
 for(size_t i=n-1;i>0;i--){size_t j=random64(&seed)%(i+1);uint32_t t=order[i];order[i]=order[j];order[j]=t;}
 for(unsigned c=0;c<k;c++){size_t off=c*length;heads[c]=order[off];for(size_t j=0;j<length;j++)nodes[order[off+j]].next=order[off+(j+1)%length];}
 uint64_t expected=0;for(unsigned c=0;c<k;c++)expected+=(uint64_t)heads[c]*(c+1);
 uint64_t (*fn)(const Node*,const uint32_t*,uint64_t)=NULL;
 switch(k){case 1:fn=chase1;break;case 2:fn=chase2;break;case 4:fn=chase4;break;case 8:fn=chase8;break;case 16:fn=chase16;break;}
 assert(fn && fn(nodes,heads,length)==expected);free(order);verify_pages(nodes,bytes,0);
 uint64_t passes=1,elapsed=0;
 for(;;){uint64_t t=ns(),answer=fn(nodes,heads,length*passes);elapsed=ns()-t;assert(answer==expected);
  if(elapsed>=(uint64_t)(target*1e9) || passes>=4096)break;
  passes*=2;
 }
 struct rusage before,after;assert(getrusage(RUSAGE_SELF,&before)==0);
 int cpu_before=sched_getcpu();uint64_t t=ns(),answer=fn(nodes,heads,length*passes);elapsed=ns()-t;int cpu_after=sched_getcpu();
 assert(getrusage(RUSAGE_SELF,&after)==0);
 assert(answer==expected && cpu_before==4 && cpu_after==4);verify_pages(nodes,bytes,0);
 uint64_t loads=(uint64_t)n*passes;
 printf("{\"mib\":%u,\"chains\":%u,\"passes\":%" PRIu64 ",\"loads\":%" PRIu64 ",\"elapsed_ns\":%" PRIu64
 ",\"ns_per_load\":%.9f,\"cpu_before\":%d,\"cpu_after\":%d,\"minor_faults\":%ld,\"major_faults\":%ld,"
 "\"voluntary_switches\":%ld,\"involuntary_switches\":%ld,\"pages_per_check\":%zu,\"page_checks\":2,\"numa_node\":0,\"node_bytes\":128,\"checksum_ok\":true}\n",
 mib,k,passes,loads,elapsed,(double)elapsed/loads,cpu_before,cpu_after,
 after.ru_minflt-before.ru_minflt,after.ru_majflt-before.ru_majflt,after.ru_nvcsw-before.ru_nvcsw,after.ru_nivcsw-before.ru_nivcsw,bytes/4096);
 munmap(nodes,bytes);return 0;
}
