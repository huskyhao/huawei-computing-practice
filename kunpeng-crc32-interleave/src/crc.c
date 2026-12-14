#include <arm_acle.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#if __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__ || !defined(__ARM_FEATURE_CRC32)
#error "Build for little-endian AArch64 with CRC32"
#endif

/* Every entry takes four adjacent packets of length n and emits four CRCs. */
static uint32_t table[256];

void build_table(void) {
    for (unsigned i = 0; i < 256; i++) {
        uint32_t v = i;
        for (unsigned j = 0; j < 8; j++)
            v = (v >> 1) ^ ((v & 1) ? 0xedb88320u : 0);
        table[i] = v;
    }
}

void byte_table(const uint8_t *p, size_t n, uint32_t *out) {
    for (int k = 0; k < 4; ++k, p += n) {
        uint32_t c = UINT32_MAX;
        for (size_t i = 0; i < n; ++i)
            c = (c >> 8) ^ table[(c ^ p[i]) & 255];
        out[k] = ~c;
    }
}

void hw_byte(const uint8_t *p, size_t n, uint32_t *out) {
    for (int k = 0; k < 4; ++k, p += n) {
        uint32_t c = UINT32_MAX;
        for (size_t i = 0; i < n; ++i)
            c = __crc32b(c, p[i]);
        out[k] = ~c;
    }
}

static inline uint64_t load64(const uint8_t *p) {
    uint64_t v;
    memcpy(&v, p, sizeof v);
    return v;
}

static inline uint32_t finish(uint32_t c, const uint8_t *p, size_t n) {
    while (n >= 8) {
        c = __crc32d(c, load64(p));
        p += 8;
        n -= 8;
    }
    while (n--) c = __crc32b(c, *p++);
    return ~c;
}

void hw_word(const uint8_t *p, size_t n, uint32_t *out) {
    for (int k = 0; k < 4; ++k, p += n)
        out[k] = finish(UINT32_MAX, p, n);
}

void serial4(const uint8_t *p, size_t n, uint32_t *out) {
    for (int k = 0; k < 4; ++k, p += n) {
        uint32_t c = UINT32_MAX;
        size_t i = 0;
        for (; n - i >= 32; i += 32) {
            c = __crc32d(c, load64(p + i));
            c = __crc32d(c, load64(p + i + 8));
            c = __crc32d(c, load64(p + i + 16));
            c = __crc32d(c, load64(p + i + 24));
        }
        out[k] = finish(c, p + i, n - i);
    }
}

void interleave4(const uint8_t *p, size_t n, uint32_t *out) {
    uint32_t a = UINT32_MAX, b = a, c = a, d = a;
    size_t i = 0;
    for (; n - i >= 8; i += 8) {
        a = __crc32d(a, load64(p + i));
        b = __crc32d(b, load64(p + n + i));
        c = __crc32d(c, load64(p + 2*n + i));
        d = __crc32d(d, load64(p + 3*n + i));
    }
    out[0] = finish(a, p + i, n - i);
    out[1] = finish(b, p + n + i, n - i);
    out[2] = finish(c, p + 2*n + i, n - i);
    out[3] = finish(d, p + 3*n + i, n - i);
}
