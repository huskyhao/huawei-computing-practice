/* Optional instrumentation of our own driver.o, linked only into the PMU binaries.
 * The unprofiled driver takes two MONOTONIC_RAW timestamps per pass.
 * Keep per-thread counters off during warm-up and verification. */
#define _GNU_SOURCE
#include <errno.h>
#include <linux/perf_event.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

static int fds[4] = {-1, -1, -1, -1}, nfd;
static const uint64_t configs[] = {
    PERF_COUNT_HW_CPU_CYCLES, PERF_COUNT_HW_INSTRUCTIONS,
    PERF_COUNT_HW_BRANCH_MISSES, PERF_COUNT_HW_BRANCH_INSTRUCTIONS
};
static const char *names[] = {"cycles", "instructions", "branch_misses", "branches"};

static void fail(const char *why) {
    perror(why);
    exit(2);
}

static void prepare(void) {
    for (int i=0; i<4; i++) {
        struct perf_event_attr attr={0};
        attr.type=PERF_TYPE_HARDWARE;
        attr.size=sizeof(attr);
        attr.config=configs[i];
        attr.disabled=1;
        attr.exclude_kernel=1;
        attr.exclude_hv=1;
        attr.read_format=PERF_FORMAT_GROUP|PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING;
        fds[i]=syscall(SYS_perf_event_open, &attr, 0, -1, fds[0], PERF_FLAG_FD_CLOEXEC);
        if (fds[i]<0) {
            if (i<2) fail(names[i]);
            break; /* Some PMUs do not expose all branch events. */
        }
        ++nfd;
    }
}

static void stop(void) {
    if (ioctl(fds[0], PERF_EVENT_IOC_DISABLE, PERF_IOC_FLAG_GROUP)) fail("disable");
    uint64_t data[7];
    if (read(fds[0],data,sizeof(data))!=(ssize_t)((3+nfd)*sizeof(uint64_t))
        || data[0]!=(uint64_t)nfd || !data[2]) fail("short group read");
    printf("{\"enabled_ns\":%llu,\"running_ns\":%llu",
           (unsigned long long)data[1],(unsigned long long)data[2]);
    for (int i=0; i<nfd; ++i) {
        printf(",\"%s\":%llu",names[i],(unsigned long long)data[3+i]);
        close(fds[i]);
    }
    puts("}");
}

int __real_clock_gettime(clockid_t, struct timespec *);
int __wrap_clock_gettime(clockid_t type, struct timespec *t) {
    static int samples;
    if (type!=CLOCK_MONOTONIC_RAW) return __real_clock_gettime(type,t);
    switch (++samples) {
        case 1: break;
        case 2: prepare(); break;
        case 3:
            if (ioctl(fds[0], PERF_EVENT_IOC_ENABLE, PERF_IOC_FLAG_GROUP)) fail("enable");
            break;
        case 4: stop(); break;
        default: exit(3);
    }
    return __real_clock_gettime(type,t);
}
