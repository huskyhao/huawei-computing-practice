#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${CC:=gcc}"
: "${PYTHON:=python3}"
: "${NUMACTL:=numactl}"
export NUMACTL
mkdir -p build logs measurements
flags=(-O3 -mtune=tsv110 -fno-tree-loop-vectorize -fno-tree-slp-vectorize -fno-loop-interchange -fno-loop-unroll-and-jam -fno-lto -Wall -Wextra -Werror -std=c11)
printf '%s\n' "${flags[*]}" > measurements/compiler-flags.txt
"$CC" --version > logs/compiler.txt
"$CC" "${flags[@]}" src/bench.c -o build/bench
"$CC" "${flags[@]}" -S src/bench.c -o measurements/kernels.s
"$CC" -O1 -g -mtune=tsv110 -fsanitize=undefined -fno-sanitize-recover=all src/bench.c -o build/check-ubsan
for policy in read_contiguous write_contiguous tile16 tile32 tile64; do
 "$NUMACTL" --physcpubind=4 --membind=0 build/check-ubsan 64 "$policy" 0.005
done > measurements/ubsan.stdout.txt 2> measurements/ubsan.stderr.txt
sha256sum src/bench.c scripts/run.py scripts/run.sh > measurements/source-sha256.txt
"$PYTHON" scripts/run.py "$@" 2>&1 | tee logs/latest-run.log
