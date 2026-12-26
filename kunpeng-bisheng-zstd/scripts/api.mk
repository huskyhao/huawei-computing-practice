include scripts/zstd.mk
private/api.o: scripts/api.c
	$(GCC) -B$(BIN_DIR)/ -std=gnu11 -O2 -march=armv8.2-a -fPIE -isystem $(GLIBC_INC) -I$(SRC)/lib -c $< -o $@
private/api/%: private/api.o private/build/%/libzstd.a
	$(LD_BEGIN) $^ $(LD_END) -o $@
