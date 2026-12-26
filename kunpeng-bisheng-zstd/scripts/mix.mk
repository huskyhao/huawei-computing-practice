# Only for the object-file crossover. Do not rebuild any Zstandard source.
include $(LAB)/scripts/zstd.mk
mix-mem:
	$(LD_BEGIN) $(OBJROOT)/driver.o libzstd.a $(LD_END) -o mem
mix-api:
	$(LD_BEGIN) $(OBJROOT)/api.o libzstd.a $(LD_END) -o api
