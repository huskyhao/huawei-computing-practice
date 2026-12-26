# Optional attribution run. Only the 41 compilation jobs get a timing wrapper.
include $(LAB)/scripts/zstd.mk
CC_CMD := $(LAB)/private/timing $(CC_CMD)
