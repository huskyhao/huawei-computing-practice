#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${CC:=gcc}"
: "${PYTHON:=python3}"
: "${NUMACTL:=numactl}"
export NUMACTL
mkdir -p build logs measurements
flags=(-O3 -std=c11 -march=armv8.2-a -mtune=tsv110 -fno-tree-vectorize -fno-tree-slp-vectorize -fno-lto -Wall -Wextra -Werror)
printf '%s\n' "${flags[*]}" > measurements/compiler-flags.txt
"$CC" --version > logs/compiler.txt
"$CC" "${flags[@]}" src/bench.c src/kernels.c -o build/bench
"$CC" "${flags[@]}" -S src/kernels.c -o measurements/kernels.s
"$CC" -O1 -g -std=c11 -fsanitize=undefined -fno-sanitize-recover=all src/bench.c src/kernels.c -o build/check-ubsan
for policy in lazy populate_write page_touch; do "$NUMACTL" --physcpubind=4 --membind=0 build/check-ubsan 8 "$policy"; done > measurements/ubsan.stdout.txt 2> measurements/ubsan.stderr.txt
sha256sum build/bench build/check-ubsan > logs/binary-sha256.txt
"$PYTHON" scripts/run.py "$@"
