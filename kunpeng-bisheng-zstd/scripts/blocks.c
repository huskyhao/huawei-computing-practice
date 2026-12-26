/* For the separate, untimed block dispatch probe. Uses declarations from the pinned source. */
#include <stdio.h>
#include "zstd_double_fast.h"
static size_t plain, ext, plain_bytes, ext_bytes;
void reset_blocks(void) { plain=ext=plain_bytes=ext_bytes=0; }
void print_blocks(void) {
    printf("{\"plain\":%zu,\"ext\":%zu,\"plain_bytes\":%zu,\"ext_bytes\":%zu}\n",
           plain,ext,plain_bytes,ext_bytes);
}

#define PARAMS ZSTD_MatchState_t *ms, SeqStore_t *seq, U32 rep[ZSTD_REP_NUM], const void *src, size_t n
size_t __real_ZSTD_compressBlock_doubleFast(PARAMS);
size_t __real_ZSTD_compressBlock_doubleFast_extDict(PARAMS);
size_t __wrap_ZSTD_compressBlock_doubleFast(PARAMS) {
    ++plain;
    plain_bytes+=n;
    return __real_ZSTD_compressBlock_doubleFast(ms,seq,rep,src,n);
}
size_t __wrap_ZSTD_compressBlock_doubleFast_extDict(PARAMS) {
    ++ext;
    ext_bytes+=n;
    return __real_ZSTD_compressBlock_doubleFast_extDict(ms,seq,rep,src,n);
}
