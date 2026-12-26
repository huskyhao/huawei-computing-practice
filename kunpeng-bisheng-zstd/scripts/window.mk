include scripts/pmu.mk
WINDOW_CC := $(GCC) -B$(BIN_DIR)/ -std=gnu11 -O2 -fPIE -march=armv8.2-a $(INCS)
private/window.o: scripts/window.c
	$(WINDOW_CC) -c $< -o $@
private/marked.o: scripts/window.c
	$(WINDOW_CC) -DTRACE_BLOCKS -c $< -o $@
private/blocks.o: scripts/blocks.c
	$(WINDOW_CC) -c $< -o $@
private/window/%: private/window.o private/build/%/libzstd.a
	$(LD_BEGIN) $^ $(LD_END) -o $@
private/dispatch/%: private/marked.o private/blocks.o private/pmu.o private/build/%/libzstd.a
	$(LD_BEGIN) --wrap=clock_gettime --wrap=ZSTD_compressBlock_doubleFast --wrap=ZSTD_compressBlock_doubleFast_extDict $^ $(LD_END) -o $@
