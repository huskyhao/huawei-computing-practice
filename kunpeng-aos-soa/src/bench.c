#define _GNU_SOURCE
#include <inttypes.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

typedef uint64_t kernel(const uint32_t *, size_t);
#define DECLARE(p) extern kernel p##aos1,p##aos2,p##aos4,p##aos8,p##soa1,p##soa2,p##soa4,p##soa8
DECLARE(scalar_);
DECLARE(auto_);
#define FUNCTIONS(p) { {p##aos1,p##aos2,p##aos4,p##aos8}, {p##soa1,p##soa2,p##soa4,p##soa8} }
static kernel *const funcs[2][2][4] = {FUNCTIONS(scalar_), FUNCTIONS(auto_)};
static const char *const builds[] = {"scalar", "auto"};
static const char *const layouts[] = {"aos", "soa"};
#define CHECK(expr) do { if (!(expr)) { fprintf(stderr, "line %d: %s\n", __LINE__, #expr); exit(1); } } while (0)
enum { MAX_N = 1u<<22, SMALL_N = 4096, PAGE = 4096, MAX_REPS = 2048 };
static void *pages[MAX_N*32/PAGE];
static int status[MAX_N*32/PAGE];
static uint64_t output[MAX_REPS];

struct dataset {
    size_t n;
    uint32_t *data[2];
    uint64_t reference[4];
};

/* Build the same eight values per record in row and column order.
 * The reference and post-fill audit have no dependency on the measured loops. */
static struct dataset make_data(size_t n) {
    CHECK(n > 0 && n <= MAX_N);
    struct dataset d = {.n = n};
    for (int l = 0; l < 2; ++l) {
        void *base = NULL;
        CHECK(posix_memalign(&base, PAGE, n*32) == 0);
        d.data[l] = base;
    }
    for (size_t i = 0; i < n; ++i) {
        uint64_t subtotal = 0;
        int t = 0;
        for (size_t j = 0; j < 8; ++j) {
            uint32_t v = (uint32_t)((i+1)*(j+3) + 17*(j+1)*(j+1));
            d.data[0][8*i+j] = v;
            d.data[1][n*j+i] = v;
            subtotal += v;
            if (j+1 == (1u<<t)) d.reference[t++] += subtotal;
        }
    }
    for (size_t i = 0; i < n; ++i)
        for (size_t j = 0; j < 8; ++j)
            CHECK(d.data[0][8*i+j] == d.data[1][n*j+i]);
    return d;
}

static void release(struct dataset d) {
    free(d.data[0]);
    free(d.data[1]);
}

static void check_kernels(const struct dataset *d) {
    for (int b = 0; b < 2; b++)
        for (int l = 0; l < 2; l++)
            for (int f = 0; f < 4; f++)
                CHECK(funcs[b][l][f](d->data[l], d->n) == d->reference[f]);
}

static void validate(void) {
    const size_t lengths[] = {1,2,3,4,5,7,8,9,15,16,17,31,32,33,63,64,65,127,128,129,4095,4096,4097};
    for (size_t k = 0; k < sizeof lengths / sizeof lengths[0]; ++k) {
        struct dataset d = make_data(lengths[k]);
        check_kernels(&d);
        release(d);
    }
    fprintf(stderr, "PASS lengths=%zu kernels=16 independent_element_and_sum_checks\n",
            sizeof lengths / sizeof lengths[0]);
}

/* A null node list queries residency without moving pages. */
static int check_location(uint32_t *p, size_t n) {
    CHECK(((uintptr_t)p % PAGE) == 0 && n*32%PAGE == 0);
    size_t count = n*32/PAGE;
    for (size_t i = 0; i < count; ++i) {
        pages[i] = (char *)p + i*PAGE;
        status[i] = -1;
    }
    CHECK(syscall(SYS_move_pages, 0, count, pages, NULL, status, 0) == 0);
    for (size_t i = 0; i < count; ++i) CHECK(status[i] == 0);
    return (int)count;
}

static uint64_t now(clockid_t id) {
    struct timespec t;
    CHECK(clock_gettime(id, &t) == 0);
    return (uint64_t)t.tv_sec * 1000000000ull + t.tv_nsec;
}

static void measure(const struct dataset *d, int round, int slot, int b, int l, int f, int reps) {
    CHECK(b>=0 && b<2 && l>=0 && l<2 && f>=0 && f<4 && reps>0 && reps<=MAX_REPS);
    kernel *fn = funcs[b][l][f];
    uint32_t *input = d->data[l];
    size_t n = d->n;
    int before = check_location(input, n);
    memset(output, 0, sizeof output);
    for (int i=0; i<2; ++i) CHECK(fn(input,n) == d->reference[f]);
    struct rusage a, z;
    CHECK(sched_getcpu() == 4);
    CHECK(getrusage(RUSAGE_THREAD,&a) == 0);
    uint64_t cpu = now(CLOCK_THREAD_CPUTIME_ID), wall = now(CLOCK_MONOTONIC_RAW);
    for (int i = 0; i < reps; ++i) output[i] = fn(input,n);
    wall = now(CLOCK_MONOTONIC_RAW) - wall;
    cpu = now(CLOCK_THREAD_CPUTIME_ID) - cpu;
    CHECK(getrusage(RUSAGE_THREAD,&z) == 0);
    CHECK(sched_getcpu() == 4);
    for (int i=0; i<reps; ++i) CHECK(output[i] == d->reference[f]);
    int after = check_location(input,n);
    printf("%d,%d,%zu,%s,%s,%d,%d,%" PRIu64 ",%d,%" PRIu64 ",%" PRIu64 ",%ld,%ld,%ld,%ld,%d,%d\n",
           round,slot,n,builds[b],layouts[l],1<<f,reps,output[0],reps,wall,cpu,
           z.ru_minflt-a.ru_minflt,z.ru_majflt-a.ru_majflt,z.ru_nvcsw-a.ru_nvcsw,
           z.ru_nivcsw-a.ru_nivcsw,before,after);
    fflush(stdout);
}

int main(int argc,char **argv) {
    CHECK(argc == 2 && sysconf(_SC_PAGESIZE) == PAGE);
    validate();
    if (!strcmp(argv[1],"check")) return 0;
    CHECK(!strcmp(argv[1],"pilot") || !strcmp(argv[1],"formal"));
    struct dataset small = make_data(SMALL_N);
    struct dataset big = make_data(!strcmp(argv[1],"pilot") ? 131072 : MAX_N);
    check_kernels(&small);
    check_kernels(&big);
    fprintf(stderr,"PASS preflight rows=%zu,%zu kernels=16\n",small.n,big.n);
    now(CLOCK_THREAD_CPUTIME_ID);
    now(CLOCK_MONOTONIC_RAW);
    puts("round,slot,rows,build,layout,fields,reps,sum,checked,wall_ns,cpu_ns,minor,major,voluntary,involuntary,pages_before_node0,pages_after_node0");
    size_t n;
    int round,slot,b,l,f,reps,got;
    while ((got=scanf("%d%d%zu%d%d%d%d",&round,&slot,&n,&b,&l,&f,&reps)) == 7) {
        CHECK(n == small.n || n == big.n);
        measure(n == small.n ? &small : &big, round,slot,b,l,f,reps);
    }
    CHECK(got == EOF);
    release(small);
    release(big);
    return 0;
}
