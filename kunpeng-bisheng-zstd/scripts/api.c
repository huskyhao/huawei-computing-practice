/* Match the CLI's streaming call pattern in memory. Only this API experiment links api.o. */
#define _GNU_SOURCE
#include <zstd.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <stdint.h>

static void fail(const char *s) {fprintf(stderr,"%s\n",s); exit(1);}
static uint64_t tick(clockid_t id) {
    struct timespec t;
    if(clock_gettime(id,&t)) fail("clock");
    return t.tv_sec*1000000000ULL+t.tv_nsec;
}
static size_t ok(size_t v) {
    if (ZSTD_isError(v)) fail(ZSTD_getErrorName(v));
    return v;
}

static size_t stream(ZSTD_CCtx *ctx,unsigned char *out,size_t cap,const unsigned char *src,size_t n) {
    size_t used=0,step=ZSTD_CStreamInSize(),maxOut=ZSTD_CStreamOutSize();
    ok(ZSTD_CCtx_reset(ctx,ZSTD_reset_session_only));
    ok(ZSTD_CCtx_setPledgedSrcSize(ctx,n));
    for(size_t offset=0;offset<n;offset+=step) {
        size_t take=n-offset < step ? n-offset : step;
        ZSTD_inBuffer in={src+offset,take,0};
        ZSTD_EndDirective end=(offset+take==n)? ZSTD_e_end : ZSTD_e_continue;
        size_t pending=1;
        while(in.pos<in.size || (end==ZSTD_e_end && pending!=0)) {
            if(used==cap) fail("output capacity");
            ZSTD_outBuffer dst={out+used,cap-used < maxOut? cap-used : maxOut,0};
            pending=ok(ZSTD_compressStream2(ctx,&dst,&in,end));
            used+=dst.pos;
        }
    }
    return used;
}

int main(int argc,char **argv) {
    if (argc!=4 && argc!=5) fail("api input.tar bulk|stream workers [dump.zst]");
    int workers=atoi(argv[3]),bulk=strcmp(argv[2],"bulk")==0;
    if((!bulk && strcmp(argv[2],"stream")) || (workers!=0 && workers!=16)) fail("config");
    FILE *f=fopen(argv[1],"rb");
    if (!f || fseek(f,0,SEEK_END)) fail("open");
    long size=ftell(f);
    if(size<=0 || fseek(f,0,SEEK_SET)) fail("size");
    size_t n=size,cap=ZSTD_compressBound(n);
    unsigned char *src=malloc(n),*out=malloc(cap),*decoded=malloc(n);
    if(!src || !out || !decoded || fread(src,1,n,f)!=n || fclose(f)) fail("input");
    memset(out,0x71,cap);
    memset(decoded,0x25,n);
    ZSTD_CCtx *ctx=ZSTD_createCCtx();
    if (!ctx || ZSTD_versionNumber()!=10507) fail("libzstd");
    ok(ZSTD_CCtx_setParameter(ctx,ZSTD_c_compressionLevel,3));
    ok(ZSTD_CCtx_setParameter(ctx,ZSTD_c_checksumFlag,1));
    ok(ZSTD_CCtx_setParameter(ctx,ZSTD_c_nbWorkers,workers));
    if(workers) ok(ZSTD_CCtx_setParameter(ctx,ZSTD_c_jobSize,1<<20));
    uint64_t elapsed=0,cpu=0;
    size_t z=0;
    for(int i=0;i<2;i++){
        cpu=tick(CLOCK_PROCESS_CPUTIME_ID);
        elapsed=tick(CLOCK_MONOTONIC_RAW);
        z=bulk?ok(ZSTD_compress2(ctx,out,cap,src,n)):stream(ctx,out,cap,src,n);
        elapsed=tick(CLOCK_MONOTONIC_RAW)-elapsed;
        cpu=tick(CLOCK_PROCESS_CPUTIME_ID)-cpu;
        if(ok(ZSTD_decompress(decoded,n,out,z))!=n || memcmp(decoded,src,n)) fail("restore");
    }
    if(argc==5){
        FILE *dump=fopen(argv[4],"wbx");
        if(!dump || fwrite(out,1,z,dump)!=z || fclose(dump)) fail("dump");
    }
    printf("{\"ns\":%llu,\"inner_cpu_ns\":%llu,\"bytes\":%zu,\"compressed\":%zu,"
           "\"stream_in\":%zu,\"stream_out\":%zu,\"verified\":true}\n",
           (unsigned long long)elapsed,(unsigned long long)cpu,n,z,ZSTD_CStreamInSize(),ZSTD_CStreamOutSize());
    ZSTD_freeCCtx(ctx);
    free(src);free(out);free(decoded);
    return 0;
}
