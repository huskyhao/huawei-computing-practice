/* One common driver object, statically linked to each libzstd.a. */
#define _GNU_SOURCE
#include <zstd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <signal.h>
#include <sys/time.h>
#include <ucontext.h>
#include <unistd.h>
#include <sys/resource.h>

static void die(const char *why) {
    fprintf(stderr,"driver: %s\n",why);
    exit(1);
}
static size_t checked(size_t code) {
    if (ZSTD_isError(code)) die(ZSTD_getErrorName(code));
    return code;
}
static uint64_t now(clockid_t clk) {
    struct timespec t;
    if (clock_gettime(clk,&t)) die("clock_gettime");
    return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;
}
static unsigned char *readbuf(const char *file, size_t *length) {
    FILE *f=fopen(file,"rb");
    if (!f || fseek(f,0,SEEK_END)) die("input");
    long n=ftell(f);
    if (n<=0 || fseek(f,0,SEEK_SET)) die("empty input");
    unsigned char *buf=malloc(n);
    if (!buf || fread(buf,1,n,f)!=(size_t)n || fclose(f)) die("read");
    *length=n;
    return buf;
}

/* Optional single-thread user-space sample run. Unused for timed requests. */
extern char __executable_start;
static volatile sig_atomic_t used;
static uintptr_t pc[65536];
static void sample(int sig, siginfo_t *info, void *raw) {
    (void)sig; (void)info;
    ucontext_t *uc=raw;
    sig_atomic_t n=used;
    if (n < (sig_atomic_t)(sizeof(pc)/sizeof(pc[0]))) {
        pc[n]=(uintptr_t)uc->uc_mcontext.pc-(uintptr_t)&__executable_start;
        used=n+1;
    }
}
static void profiling(int on) {
    struct itimerval it={{0,0},{0,0}};
    if (on) {
        struct sigaction a={0};
        a.sa_flags=SA_SIGINFO|SA_RESTART;
        a.sa_sigaction=sample;
        sigemptyset(&a.sa_mask);
        if (sigaction(SIGPROF,&a,0)) die("sigaction");
        it.it_value.tv_usec=it.it_interval.tv_usec=1000;
    }
    if (setitimer(ITIMER_PROF,&it,NULL)) die("setitimer");
}

int main(int argc, char **argv) {
    if (argc!=5 && argc!=6) die("mem compress|decompress input.tar fixed.zst workers [profile.txt]");
    int enc=strcmp(argv[1],"compress")==0, workers=atoi(argv[4]), profile=argc==6;
    if ((!enc && strcmp(argv[1],"decompress")) || workers<0 || workers>16 ||
        (workers && (!enc || profile)) || ZSTD_versionNumber()!=10507) die("bad setup");
    size_t n=0, zn=0;
    unsigned char *src=readbuf(argv[2],&n);
    unsigned char *stream=enc ? NULL : readbuf(argv[3],&zn);
    size_t cap=ZSTD_compressBound(n);
    unsigned char *out=malloc(cap), *restore=enc ? malloc(n) : out;
    if (!out || !restore) die("malloc");
    memset(out,0x71,cap);
    memset(restore,0x25,n);
    ZSTD_CCtx *c=ZSTD_createCCtx();
    ZSTD_DCtx *d=ZSTD_createDCtx();
    if (!c || !d) die("ctx");
    checked(ZSTD_CCtx_setParameter(c,ZSTD_c_compressionLevel,3));
    checked(ZSTD_CCtx_setParameter(c,ZSTD_c_checksumFlag,1));
    checked(ZSTD_CCtx_setParameter(c,ZSTD_c_nbWorkers,workers));
    if (workers) checked(ZSTD_CCtx_setParameter(c,ZSTD_c_jobSize,1<<20));
    size_t size=0;
    uint64_t ns=0,cpu_ns=0;
    int count=0;
    /* Session reset is implicit in compress2/decompressDCtx. Warm and validate first. */
    for (int warm=1; warm>=0; --warm) {
        if (profile && !warm) profiling(1);
        uint64_t cpu=now(CLOCK_PROCESS_CPUTIME_ID), t=now(CLOCK_MONOTONIC_RAW);
        do {
            size=enc ? checked(ZSTD_compress2(c,out,cap,src,n)) :
                       checked(ZSTD_decompressDCtx(d,restore,n,stream,zn));
            ++count;
        } while (profile && !warm && now(CLOCK_MONOTONIC_RAW)-t<10000000000ull);
        ns=now(CLOCK_MONOTONIC_RAW)-t;
        cpu_ns=now(CLOCK_PROCESS_CPUTIME_ID)-cpu;
        if (profile && !warm) profiling(0);
        size_t got=enc ? checked(ZSTD_decompressDCtx(d,restore,n,out,size)) : size;
        if (got!=n || memcmp(src,restore,n)) die("byte mismatch");
        if (warm) count=0;
    }
    if (profile) {
        FILE *f=fopen(argv[5],"wx");
        if (!f) die("profile output");
        for (int i=0; i<used; i++) fprintf(f,"%lx\n",(unsigned long)pc[i]);
        if (fclose(f)) die("write profile");
    }
    printf("{\"ns\":%llu,\"inner_cpu_ns\":%llu,\"bytes\":%zu,\"compressed\":%zu,"
           "\"iterations\":%d,\"verified\":true,\"version\":%u,\"samples\":%d}\n",
           (unsigned long long)ns,(unsigned long long)cpu_ns,n,enc?size:zn,count,
           ZSTD_versionNumber(),(int)used);
    ZSTD_freeCCtx(c);
    ZSTD_freeDCtx(d);
    free(src);free(out);free(stream);
    if (enc) free(restore);
    return 0;
}
