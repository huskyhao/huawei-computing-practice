/* Test exactly one experimental flag with v1.5.7 static libraries on AArch64.
 * We own the entire immutable input. Never use stableInBuffer on a recycled read buffer. */
#define _GNU_SOURCE
#define ZSTD_STATIC_LINKING_ONLY
#include <zstd.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>

static void fail(const char *why) { fprintf(stderr, "%s\n", why); exit(1); }
static size_t ok(size_t x) {
    if (ZSTD_isError(x)) fail(ZSTD_getErrorName(x));
    return x;
}
static uint64_t ns(clockid_t type) {
    struct timespec t;
    if (clock_gettime(type,&t)) fail("clock");
    return t.tv_sec*1000000000ULL + t.tv_nsec;
}
/* Both variants see exactly the same packet boundaries, output buffers,
 * pledge, and input pointer. Only Zstd can advance pos. */
static size_t grow(ZSTD_CCtx *c, unsigned char *out, size_t cap,
                   const unsigned char *src, size_t n, size_t *calls) {
    ok(ZSTD_CCtx_reset(c,ZSTD_reset_session_only));
    ok(ZSTD_CCtx_setPledgedSrcSize(c,n));
    ZSTD_inBuffer in = {src,0,0};
    size_t used=0, step=ZSTD_CStreamInSize(), space=ZSTD_CStreamOutSize();
    *calls=0;
    while (in.size<n) {
        in.size += n-in.size<step ? n-in.size : step;
        ZSTD_EndDirective mode=in.size==n ? ZSTD_e_end : ZSTD_e_continue;
        size_t pending;
        do {
            if (used>=cap) fail("bound");
            ZSTD_outBuffer dst={out+used,cap-used<space ? cap-used : space,0};
            size_t before=in.pos;
            pending=ok(ZSTD_compressStream2(c,&dst,&in,mode));
            ++*calls;
            if (!dst.pos && in.pos==before && pending && in.pos<in.size) break;
            used+=dst.pos;
        } while (in.pos<in.size || (mode==ZSTD_e_end && pending));
    }
    if (in.pos!=n) fail("incomplete input");
    return used;
}

#ifdef TRACE_BLOCKS
void reset_blocks(void);
void print_blocks(void);
#endif

int main(int argc,char **argv) {
    if (argc!=4) fail("window input.tar 0|1 new_output.zst");
    int stable=atoi(argv[2]);
    FILE *f=fopen(argv[1],"rb");
    if (!f || fseek(f,0,SEEK_END)) fail("open");
    long len=ftell(f);
    if (len<=0 || fseek(f,0,SEEK_SET)) fail("empty input");
    size_t n=len,cap=ZSTD_compressBound(n);
    unsigned char *input=malloc(n),*out=malloc(cap),*restored=malloc(n);
    if (!input || !out || !restored || fread(input,1,n,f)!=n || fclose(f)) fail("read");
    memset(out,0x71,cap);
    ZSTD_CCtx *c=ZSTD_createCCtx();
    if (!c || ZSTD_versionNumber()!=10507 || (stable!=0 && stable!=1)) fail("setup");
    ok(ZSTD_CCtx_setParameter(c,ZSTD_c_compressionLevel,3));
    ok(ZSTD_CCtx_setParameter(c,ZSTD_c_nbWorkers,0));
    ok(ZSTD_CCtx_setParameter(c,ZSTD_c_checksumFlag,1));
    ok(ZSTD_CCtx_setParameter(c,ZSTD_c_stableInBuffer,stable));
    size_t z=0,calls=0;
    uint64_t dt=0,cpu=0;
    for (int pass=0;pass<2;++pass) {
#ifdef TRACE_BLOCKS
        reset_blocks();
#endif
        cpu=ns(CLOCK_PROCESS_CPUTIME_ID);
        dt=ns(CLOCK_MONOTONIC_RAW);
        z=grow(c,out,cap,input,n,&calls);
        dt=ns(CLOCK_MONOTONIC_RAW)-dt;
        cpu=ns(CLOCK_PROCESS_CPUTIME_ID)-cpu;
        if (ok(ZSTD_decompress(restored,n,out,z))!=n || memcmp(input,restored,n)) fail("bytes");
    }
    FILE *g=fopen(argv[3],"wbx");
    if (!g || fwrite(out,1,z,g)!=z || fclose(g)) fail("write");
#ifdef TRACE_BLOCKS
    print_blocks();
#endif
    printf("{\"bytes\":%zu,\"compressed\":%zu,\"calls\":%zu,\"step\":%zu,"
           "\"ns\":%llu,\"inner_cpu_ns\":%llu,\"verified\":true}\n",
           n,z,calls,ZSTD_CStreamInSize(),(unsigned long long)dt,(unsigned long long)cpu);
    ZSTD_freeCCtx(c);
    free(input); free(out); free(restored);
    return 0;
}
