/* Additional traversal control. Import exactly the dataset, references,
 * clock and page-query helpers of the archived main experiment. */
#define main main_experiment_entry
#include "bench.c"
#undef main

static kernel *select_scan(int layout, int flat) {
    /* auto_soa1 reads p[i]. For a flat sweep, n is the number of words. */
    return flat ? auto_soa1 : funcs[1][layout][3];
}

static void test_order(const struct dataset *d) {
    for (int l=0; l<2; ++l)
        for (int flat=0; flat<2; ++flat) {
            kernel *fn = select_scan(l,flat);
            CHECK(fn(d->data[l],flat ? d->n*8 : d->n) == d->reference[3]);
        }
}

static void run_order(const struct dataset *d, int r, int slot, int l, int flat, int reps) {
    CHECK(l>=0 && l<2 && flat>=0 && flat<2 && reps>0 && reps<=MAX_REPS);
    kernel *fn = select_scan(l,flat);
    uint32_t *input = d->data[l];
    size_t n = d->n, count = flat ? n*8 : n;
    int before = check_location(input,n);
    memset(output,0,sizeof output);
    for (int i=0; i<2; ++i) CHECK(fn(input,count) == d->reference[3]);
    struct rusage a,z;
    CHECK(sched_getcpu() == 4);
    CHECK(getrusage(RUSAGE_THREAD,&a) == 0);
    uint64_t cpu = now(CLOCK_THREAD_CPUTIME_ID), wall = now(CLOCK_MONOTONIC_RAW);
    for (int i=0; i<reps; ++i) output[i] = fn(input,count);
    wall = now(CLOCK_MONOTONIC_RAW) - wall;
    cpu = now(CLOCK_THREAD_CPUTIME_ID) - cpu;
    CHECK(getrusage(RUSAGE_THREAD,&z) == 0);
    CHECK(sched_getcpu() == 4);
    for (int i=0; i<reps; ++i) CHECK(output[i] == d->reference[3]);
    int after = check_location(input,n);
    printf("%d,%d,%zu,%s,%s,8,%d,%" PRIu64 ",%d,%" PRIu64 ",%" PRIu64 ",%ld,%ld,%ld,%ld,%d,%d\n",
           r,slot,n,flat?"flat":"record",layouts[l],reps,output[0],reps,wall,cpu,
           z.ru_minflt-a.ru_minflt,z.ru_majflt-a.ru_majflt,z.ru_nvcsw-a.ru_nvcsw,
           z.ru_nivcsw-a.ru_nivcsw,before,after);
    fflush(stdout);
}

int main(int argc, char **argv) {
    CHECK(argc == 2 && sysconf(_SC_PAGESIZE) == PAGE);
    const size_t sizes[] = {1,2,3,4,5,7,8,9,15,16,17,31,32,33,63,64,65,127,128,129,4095,4096,4097};
    for (size_t i=0; i<sizeof sizes/sizeof sizes[0]; ++i) {
        struct dataset d = make_data(sizes[i]);
        test_order(&d);
        release(d);
    }
    fprintf(stderr,"PASS lengths=%zu scans=4 record_and_flat\n",sizeof sizes/sizeof sizes[0]);
    if (!strcmp(argv[1],"check")) return 0;
    CHECK(!strcmp(argv[1],"pilot") || !strcmp(argv[1],"formal"));
    struct dataset small = make_data(SMALL_N);
    struct dataset big = make_data(!strcmp(argv[1],"pilot") ? 131072 : MAX_N);
    test_order(&small);
    test_order(&big);
    fprintf(stderr,"PASS preflight rows=%zu,%zu scans=4\n",small.n,big.n);
    now(CLOCK_THREAD_CPUTIME_ID);
    now(CLOCK_MONOTONIC_RAW);
    puts("round,slot,rows,order,layout,fields,reps,sum,checked,wall_ns,cpu_ns,minor,major,voluntary,involuntary,pages_before_node0,pages_after_node0");
    size_t n;
    int r,slot,l,flat,reps,got;
    while ((got=scanf("%d%d%zu%d%d%d",&r,&slot,&n,&l,&flat,&reps)) == 6) {
        CHECK(n == small.n || n == big.n);
        run_order(n == small.n ? &small : &big,r,slot,l,flat,reps);
    }
    CHECK(got == EOF);
    release(small);
    release(big);
    return 0;
}
