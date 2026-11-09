#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${CC:=gcc}"
: "${NUMACTL:=numactl}"
test ! -e measurements/kernel-check.txt
"$CC" -O1 -g -std=c11 -fsanitize=undefined -fno-sanitize-recover=all src/check_kernels.c src/kernels.c -o build/check-kernels
"$NUMACTL" --physcpubind=4 --membind=0 build/check-kernels > measurements/kernel-check.txt
