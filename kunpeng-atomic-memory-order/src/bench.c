#define _GNU_SOURCE
#include <assert.h>
#include <inttypes.h>
#include <pthread.h>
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
typedef void (*Kernel)(uint64_t*,uint64_t);
static uint64_t ns(clockid_t c){struct timespec t;assert(clock_gettime(c,&t)==0);return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
static void pin(int cpu){cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu,&set);assert(sched_setaffinity(0,sizeof(set),&set)==0);}
static void page_node(uint64_t *counter){void *pages[]={counter};int status=-1;assert(syscall(SYS_move_pages,0,1,pages,NULL,&status,0)==0 && status==0);}
__attribute__((noinline)) static void increment_relaxed(uint64_t *counter,uint64_t iterations){
 for(uint64_t i=0;i<iterations;i++)__atomic_fetch_add(counter,1,__ATOMIC_RELAXED);
}
__attribute__((noinline)) static void increment_acq_rel(uint64_t *counter,uint64_t iterations){
 for(uint64_t i=0;i<iterations;i++)__atomic_fetch_add(counter,1,__ATOMIC_ACQ_REL);
}
__attribute__((noinline)) static void increment_seq_cst(uint64_t *counter,uint64_t iterations){
 for(uint64_t i=0;i<iterations;i++)__atomic_fetch_add(counter,1,__ATOMIC_SEQ_CST);
}

typedef struct __attribute__((aligned(128))) {
 uint64_t *counter,iterations,start,end,cpu_ns;
 Kernel fn;pthread_barrier_t *barrier;int cpu,cpu_start,cpu_end;
 long minor_faults,major_faults,involuntary_switches;
} Worker;
typedef struct {uint64_t elapsed_ns,cpu_sum_ns,start_skew_ns;long minor,major,switches;} Result;
static void *work(void *ptr){
 Worker *w=ptr;pin(w->cpu);
 int rc=pthread_barrier_wait(w->barrier);assert(rc==0 || rc==PTHREAD_BARRIER_SERIAL_THREAD);
 struct rusage before,after;assert(getrusage(RUSAGE_THREAD,&before)==0);
 w->cpu_start=sched_getcpu();w->start=ns(CLOCK_MONOTONIC_RAW);uint64_t c0=ns(CLOCK_THREAD_CPUTIME_ID);
 w->fn(w->counter,w->iterations);
 w->cpu_ns=ns(CLOCK_THREAD_CPUTIME_ID)-c0;w->end=ns(CLOCK_MONOTONIC_RAW);w->cpu_end=sched_getcpu();
 assert(getrusage(RUSAGE_THREAD,&after)==0);
 assert(w->cpu_start==w->cpu && w->cpu_end==w->cpu);
 w->minor_faults=after.ru_minflt-before.ru_minflt;w->major_faults=after.ru_majflt-before.ru_majflt;w->involuntary_switches=after.ru_nivcsw-before.ru_nivcsw;
 return NULL;
}
static Result run(uint64_t *counter,unsigned threads,uint64_t iterations,Kernel fn){
 __atomic_store_n(counter,0,__ATOMIC_RELAXED);
 pthread_t ids[4];Worker workers[4];pthread_barrier_t barrier;
 assert(pthread_barrier_init(&barrier,NULL,threads+1)==0);
 memset(workers,0,sizeof(workers));
 for(unsigned i=0;i<threads;i++){
  workers[i].counter=counter;workers[i].iterations=iterations;workers[i].fn=fn;workers[i].barrier=&barrier;workers[i].cpu=4+(int)i;
  assert(pthread_create(&ids[i],NULL,work,&workers[i])==0);
 }
 int rc=pthread_barrier_wait(&barrier);assert(rc==0 || rc==PTHREAD_BARRIER_SERIAL_THREAD);
 for(unsigned i=0;i<threads;i++)assert(pthread_join(ids[i],NULL)==0);
 assert(__atomic_load_n(counter,__ATOMIC_RELAXED)==iterations*threads);
 assert(pthread_barrier_destroy(&barrier)==0);
 uint64_t first=UINT64_MAX,last=0,last_start=0;Result result={0};
 for(unsigned i=0;i<threads;i++){
  if(workers[i].start<first)first=workers[i].start;
  if(workers[i].start>last_start)last_start=workers[i].start;
  if(workers[i].end>last)last=workers[i].end;
  result.cpu_sum_ns+=workers[i].cpu_ns;result.minor+=workers[i].minor_faults;result.major+=workers[i].major_faults;result.switches+=workers[i].involuntary_switches;
 }
 result.elapsed_ns=last-first;result.start_skew_ns=last_start-first;return result;
}
int main(int argc,char **argv){
 if(argc!=4)return 2;
 unsigned threads=(unsigned)strtoul(argv[1],NULL,10);double target=strtod(argv[3],NULL);
 if((threads!=1 && threads!=2 && threads!=4)||target<0 || target>1)return 2;
 Kernel fn=NULL;
 if(!strcmp(argv[2],"relaxed"))fn=increment_relaxed;
 if(!strcmp(argv[2],"acq_rel"))fn=increment_acq_rel;
 if(!strcmp(argv[2],"seq_cst"))fn=increment_seq_cst;
 if(!fn)return 2;
 assert(__atomic_always_lock_free(8,0));pin(12);
 uint64_t *counter=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(counter!=MAP_FAILED);
 __atomic_store_n(counter,0,__ATOMIC_RELAXED);assert(((uintptr_t)counter%128)==0);page_node(counter);
 uint64_t iterations=target==0?1000:100000;
 if(target>0){
  (void)run(counter,threads,10000,fn);
  for(;;){Result r=run(counter,threads,iterations,fn);if(r.elapsed_ns>=target*1e9 || iterations>=32000000)break;iterations*=2;}
 }
 Result r=run(counter,threads,iterations,fn);page_node(counter);
 printf("{\"threads\":%u,\"policy\":\"%s\",\"iterations_per_thread\":%" PRIu64 ",\"operations\":%" PRIu64 ",\"elapsed_ns\":%" PRIu64
 ",\"cpu_sum_ns\":%" PRIu64 ",\"start_skew_ns\":%" PRIu64 ",\"minor_faults\":%ld,\"major_faults\":%ld,\"involuntary_switches\":%ld,"
 "\"controller_cpu\":12,\"first_worker_cpu\":4,\"numa_node\":0,\"page_checks\":2,\"counter\":%" PRIu64 ",\"lock_free\":true,\"correct\":true}\n",
 threads,argv[2],iterations,iterations*threads,r.elapsed_ns,r.cpu_sum_ns,r.start_skew_ns,r.minor,r.major,r.switches,__atomic_load_n(counter,__ATOMIC_RELAXED));
 munmap(counter,4096);return 0;
}
