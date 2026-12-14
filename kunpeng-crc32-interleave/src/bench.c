#define _GNU_SOURCE
#include <asm/hwcap.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/auxv.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

typedef void kernel(const uint8_t *, size_t, uint32_t *);
extern kernel byte_table, hw_byte, hw_word, serial4, interleave4;
extern void build_table(void);
enum { COUNT = 5, MAX_N = 65536, PAGE = 4096 };
static kernel *const functions[] = {byte_table, hw_byte, hw_word, serial4, interleave4};
static const char *const names[] = {"byte_table", "hw_byte", "hw_word", "serial4", "interleave4"};
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed: %s, line %d\n", #x, __LINE__); exit(1); } } while (0)

/* Independent bit-at-a-time reference, kept outside all timed regions. */
static uint32_t reference(const uint8_t *p, size_t n) {
    uint32_t c = UINT32_MAX;
    while (n--) {
        c ^= *p++;
        for (unsigned j = 0; j < 8; j++)
            c = (c >> 1) ^ ((0u - (c & 1)) & 0xedb88320u);
    }
    return ~c;
}

static void expect(const uint8_t *p, size_t n, uint32_t *out) {
    for (int k = 0; k < 4; ++k)
        out[k] = reference(p + k*n, n);
}

static void check_all(const uint8_t *p, size_t n) {
    uint32_t ref[4], out[4];
    expect(p, n, ref);
    for (int k = 0; k < COUNT; ++k) {
        memset(out, 0xa5, sizeof out);
        functions[k](p, n, out);
        CHECK(memcmp(out, ref, sizeof ref) == 0);
    }
}

static void validate(const uint8_t *p) {
    const uint8_t known[] = "123456789123456789123456789123456789";
    CHECK(reference(known, 9) == 0xcbf43926u);
    check_all(known, 9);
    const size_t extra[] = {511, 512, 513, 1499, 1500, 1501, 4095, 4096, 4097, 65535, 65536};
    for (int start = 0; start < 8; ++start) {
        for (size_t n = 0; n <= 257; ++n)
            check_all(p + start, n);
        for (size_t i = 0; i < sizeof(extra) / sizeof(extra[0]); ++i)
            check_all(p + start, extra[i]);
    }
    fprintf(stderr, "PASS HWCAP_CRC32 known=cbf43926 offsets=8 lengths=269 kernels=5 outputs=4\n");
}

static int locations(uint8_t *p, size_t n) {
    void *pages[4*MAX_N/PAGE];
    int status[4*MAX_N/PAGE];
    int count = (int)((4*n + PAGE - 1) / PAGE);
    for (int i = 0; i < count; i++)
        pages[i] = p + i*PAGE;
    /* A null nodes argument only queries this process's own mapping. */
    CHECK(syscall(SYS_move_pages, 0, count, pages, NULL, status, 0) == 0);
    for (int i = 0; i < count; i++) CHECK(status[i] == 0);
    return count;
}

static uint64_t now(clockid_t clock) {
    struct timespec t;
    CHECK(clock_gettime(clock, &t) == 0);
    return (uint64_t)t.tv_sec * 1000000000ull + t.tv_nsec;
}

static void measure(uint8_t *p, int round, int slot, size_t n, int method, int reps) {
    CHECK(n >= 1 && n <= MAX_N && reps > 0 && method >= 0 && method < COUNT);
    kernel *fn = functions[method];
    uint32_t ref[4], out[4];
    expect(p, n, ref);
    int first_pages = locations(p, n);
    for (int i = 0; i < 16; ++i) fn(p, n, out);
    CHECK(memcmp(out, ref, sizeof out) == 0);
    struct rusage r0, r1;
    CHECK(sched_getcpu() == 4);
    CHECK(getrusage(RUSAGE_THREAD, &r0) == 0);
    uint64_t c0 = now(CLOCK_THREAD_CPUTIME_ID), w0 = now(CLOCK_MONOTONIC_RAW);
    for (int i = 0; i < reps; ++i) fn(p, n, out);
    uint64_t wall = now(CLOCK_MONOTONIC_RAW) - w0, cpu = now(CLOCK_THREAD_CPUTIME_ID) - c0;
    CHECK(getrusage(RUSAGE_THREAD, &r1) == 0);
    CHECK(sched_getcpu() == 4);
    CHECK(memcmp(out, ref, sizeof out) == 0);
    int last_pages = locations(p, n);
    printf("%d,%d,%zu,%s,%d,%" PRIu64 ",%" PRIu64 ",%ld,%ld,%ld,%ld,%d,%d,%08x,%08x,%08x,%08x\n",
           round, slot, n, names[method], reps, wall, cpu,
           r1.ru_minflt-r0.ru_minflt, r1.ru_majflt-r0.ru_majflt,
           r1.ru_nvcsw-r0.ru_nvcsw, r1.ru_nivcsw-r0.ru_nivcsw,
           first_pages, last_pages, out[0], out[1], out[2], out[3]);
    fflush(stdout);
}

int main(int argc, char **argv) {
    CHECK((getauxval(AT_HWCAP) & HWCAP_CRC32) != 0);
    CHECK(sysconf(_SC_PAGESIZE) == PAGE);
    CHECK(argc == 1 || (argc == 2 && !strcmp(argv[1], "--check")));
    build_table();
    uint8_t *p = NULL;
    CHECK(posix_memalign((void **)&p, PAGE, 4*MAX_N + PAGE) == 0);
    uint32_t s = 0x12345678u;
    for (size_t i = 0; i < 4*MAX_N + PAGE; ++i) {
        s = s * 1664525u + 1013904223u;
        p[i] = (uint8_t)(s >> 24);
    }
    validate(p);
    if (argc == 1) {
        now(CLOCK_THREAD_CPUTIME_ID);
        now(CLOCK_MONOTONIC_RAW);
        puts("round,slot,length,method,reps,wall_ns,cpu_ns,minor,major,voluntary,involuntary,pages_before_node0,pages_after_node0,crc0,crc1,crc2,crc3");
        int r, slot, method, reps, got;
        size_t n;
        while ((got = scanf("%d%d%zu%d%d", &r, &slot, &n, &method, &reps)) == 5)
            measure(p, r, slot, n, method, reps);
        CHECK(got == EOF);
    }
    free(p);
    return 0;
}
