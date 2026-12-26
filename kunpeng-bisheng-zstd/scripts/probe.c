#include <stdio.h>
#ifndef __aarch64__
#error AArch64 required
#endif
int main(void) {
#ifdef __clang__
    puts("Clang front end " __clang_version__);
#else
    puts("GCC front end " __VERSION__);
#endif
    return 0;
}
