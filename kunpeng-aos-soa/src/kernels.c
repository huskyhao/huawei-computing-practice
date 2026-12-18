#include <stddef.h>
#include <stdint.h>

/* Eight 32-bit values per record. Same row loop and reduction for both layouts.
 * Read through flat uint32_t arrays to make padding impossible. */
#define JOIN_(a,b) a##b
#define JOIN(a,b) JOIN_(a,b)
#define COL(j) ((uint64_t) value(j))
#define ONE COL(0)
#define TWO ONE + COL(1)
#define FOUR TWO + COL(2) + COL(3)
#define EIGHT FOUR + COL(4) + COL(5) + COL(6) + COL(7)
#define KERNEL(name, expression)                                   \
uint64_t JOIN(PREFIX,name)(const uint32_t *p, size_t n) {          \
    uint64_t sum = 0;                                              \
    for (size_t i = 0; i < n; ++i) sum += expression;             \
    return sum;                                                    \
}

#define value(j) p[i*8 + (j)]
KERNEL(aos1, ONE)
KERNEL(aos2, TWO)
KERNEL(aos4, FOUR)
KERNEL(aos8, EIGHT)
#undef value

#define value(j) p[(j)*n + i]
KERNEL(soa1, ONE)
KERNEL(soa2, TWO)
KERNEL(soa4, FOUR)
KERNEL(soa8, EIGHT)
#undef value
