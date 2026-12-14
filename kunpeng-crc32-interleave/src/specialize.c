/* Controlled rebuild: retain the general API and fallback, but expose
   n=64 to the compiler on both hot paths. Only benchmark n=64 here. */
#define serial4 generic_serial4
#define interleave4 generic_interleave4
#include "crc.c"
#undef serial4
#undef interleave4

void serial4(const uint8_t *p, size_t n, uint32_t *out) {
    if (n == 64) generic_serial4(p, 64, out);
    else generic_serial4(p, n, out);
}

void interleave4(const uint8_t *p, size_t n, uint32_t *out) {
    if (n == 64) generic_interleave4(p, 64, out);
    else generic_interleave4(p, n, out);
}
