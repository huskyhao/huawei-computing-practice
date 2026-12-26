# From the project root. Reuse driver.o and the selected static library as-is.
include scripts/zstd.mk

private/pmu.o: scripts/pmu.c
	$(GCC) -B$(BIN_DIR)/ -O2 -fPIE -std=gnu11 -march=armv8.2-a -isystem $(GLIBC_INC) -c $< -o $@

private/pmu/%: private/driver.o private/pmu.o private/build/%/libzstd.a
	$(LD_BEGIN) --wrap=clock_gettime $^ $(LD_END) -o $@
