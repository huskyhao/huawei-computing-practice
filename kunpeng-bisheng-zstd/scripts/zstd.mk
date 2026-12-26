# Use the same upstream source sets as the static CMake targets on AArch64.
# No configure probes, C++ tests, install, dependency builds or compiler caches.
ifeq ($(TOOL),bs)
  DRIVER := $(BISHENG) --target=aarch64-unknown-linux-gnu -resource-dir=$(BS_RESOURCE) -fno-integrated-as
else ifeq ($(TOOL),gcc)
  DRIVER := $(GCC)
else
  $(error TOOL must be bs or gcc)
endif

LIBSRC := $(sort $(wildcard $(SRC)/lib/common/*.c $(SRC)/lib/compress/*.c $(SRC)/lib/decompress/*.c $(SRC)/lib/dictBuilder/*.c))
CLISRC := $(sort $(wildcard $(SRC)/programs/*.c))
LIBOBJ := $(patsubst $(SRC)/%.c,%.o,$(LIBSRC))
CLIOBJ := $(patsubst $(SRC)/%.c,%.o,$(CLISRC))
COMMON := -O$(OPT) -std=gnu11 -march=armv8.2-a -mtune=generic -fno-lto -fPIE -fstack-protector-strong -pthread -DNDEBUG -D_FORTIFY_SOURCE=2 -DXXH_NAMESPACE=ZSTD_ -DZSTD_DISABLE_ASM -DZSTD_MULTITHREAD -DZSTD_LEGACY_SUPPORT=0
INCS := -I$(SRC)/lib -I$(SRC)/lib/common -I$(SRC)/lib/compress -I$(SRC)/lib/decompress -I$(SRC)/lib/dictBuilder -I$(SRC)/programs -isystem $(GLIBC_INC)
CC_CMD := $(DRIVER) -B$(BIN_DIR)/ $(COMMON) $(INCS)
LD_BEGIN := $(BIN_DIR)/ld -pie -z relro -z now -z noexecstack --build-id=sha1 --dynamic-linker $(LOADER) -rpath $(GLIBC_DIR):$(GCC_RT) -L$(LIBGCC_DIR) -L$(GLIBC_DIR) -L$(GCC_RT) $(GLIBC_DIR)/Scrt1.o $(GLIBC_DIR)/crti.o $(LIBGCC_DIR)/crtbeginS.o
LD_END := --start-group -lgcc -lgcc_eh -lpthread -lm -lc --end-group $(LIBGCC_DIR)/crtendS.o $(GLIBC_DIR)/crtn.o
TESTUTIL := programs/datagen.o programs/util.o programs/timefn.o

.PHONY: all
all: zstd
libzstd.a: $(LIBOBJ)
	$(BIN_DIR)/ar rcsD $@ $^
zstd: $(CLIOBJ) libzstd.a
	$(LD_BEGIN) $^ $(LD_END) -o $@
fuzzer: tests/fuzzer.o $(TESTUTIL) libzstd.a
	$(LD_BEGIN) $^ $(LD_END) -o $@
zstreamtest: tests/zstreamtest.o tests/seqgen.o tests/external_matchfinder.o $(TESTUTIL) libzstd.a
	$(LD_BEGIN) $^ $(LD_END) -o $@
mem: $(LAB)/private/driver.o libzstd.a
	$(LD_BEGIN) $^ $(LD_END) -o $@
probe: probe.o
	$(LD_BEGIN) $^ $(LD_END) -o $@
probe.o: $(LAB)/scripts/probe.c
	$(CC_CMD) -v -c $< -o $@
$(LIBOBJ) $(CLIOBJ) tests/fuzzer.o tests/zstreamtest.o tests/seqgen.o tests/external_matchfinder.o: %.o: $(SRC)/%.c
	$(CC_CMD) -c $< -o $@
