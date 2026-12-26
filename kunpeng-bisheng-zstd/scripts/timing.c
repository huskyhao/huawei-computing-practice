/* Only for diagnostic object builds. Forward the exact driver and arguments.
 * Avoid global log locks: each object has its own sidecar, outside the timer. */
#define _GNU_SOURCE
#include <stdio.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>
#include <string.h>
#include <errno.h>
static long long now(void) {
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)!=0) _exit(126);
    return t.tv_sec*1000000000LL+t.tv_nsec;
}
int main(int argc,char **argv) {
    if (argc<4 || strcmp(argv[argc-2],"-o")) return 125;
    char path[512];
    if (snprintf(path,sizeof(path),"%s.time",argv[argc-1])>=(int)sizeof(path)) return 125;
    long long begin=now();
    pid_t pid=fork();
    if (pid<0) return 125;
    if (!pid) {
        execv(argv[1],argv+1);
        _exit(127);
    }
    int status;
    struct rusage usage;
    while(wait4(pid,&status,0,&usage)<0) if (errno!=EINTR) return 125;
    long long end=now();
    if(!WIFEXITED(status) || WEXITSTATUS(status)) return 125;
    FILE *out=fopen(path,"wx");
    if(!out) return 125;
    long long cpu=(usage.ru_utime.tv_sec+usage.ru_stime.tv_sec)*1000000LL+
                   usage.ru_utime.tv_usec+usage.ru_stime.tv_usec;
    fprintf(out,"%lld %lld %lld %ld\n",begin,end,cpu,usage.ru_maxrss);
    return fclose(out)!=0;
}
