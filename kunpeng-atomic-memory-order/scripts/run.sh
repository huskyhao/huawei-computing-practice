#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${CC:=gcc}"
: "${PYTHON:=python3}"
: "${NUMACTL:=numactl}"
export NUMACTL
mkdir -p build logs measurements
flags=(-O3 -std=c11 -march=armv8.2-a+lse -mtune=tsv110 -mno-outline-atomics -fno-lto -fno-ipa-icf -pthread -Wall -Wextra -Werror)
printf '%s\n' "${flags[*]}" > measurements/compiler-flags.txt
"$CC" --version > logs/compiler.txt
"$CC" "${flags[@]}" src/bench.c -o build/bench
"$CC" "${flags[@]}" -S src/bench.c -o measurements/kernels.s
"$CC" -O1 -g -march=armv8.2-a+lse -mtune=tsv110 -pthread -fsanitize=undefined -fno-sanitize-recover=all src/bench.c -o build/check-ubsan
for mode in relaxed acq_rel seq_cst; do
 "$NUMACTL" --physcpubind=4-7,12 --membind=0 build/check-ubsan 2 "$mode" 0
done > measurements/ubsan.stdout.txt 2> measurements/ubsan.stderr.txt
sha256sum src/bench.c scripts/run.py scripts/run.sh > measurements/source-sha256.txt
"$PYTHON" scripts/run.py "$@" 2>&1 | tee logs/latest-run.log
