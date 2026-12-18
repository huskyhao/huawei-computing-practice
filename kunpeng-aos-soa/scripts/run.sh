#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C
if [[ $# != 2 || ! "$1" =~ ^[a-zA-Z0-9_-]+$ || ! "$2" =~ ^(pilot|formal)$ ]]; then
    echo 'usage: bash scripts/run.sh NEW_LABEL pilot|formal' >&2
    exit 2
fi
dir="measurements/$1"
bin="build/$1"
mkdir -p logs build measurements
mkdir "$dir"
mkdir "$bin"
exec > >(tee "logs/$1.log") 2>&1
set -x
date -Is
id -un
uname -srm
uptime
lscpu
cat /etc/os-release
gcc --version
objdump --version
python3 --version
numactl --version
bind=(numactl --physcpubind=4 --membind=0)
"${bind[@]}" numactl --show
echo "$2" > "$dir/mode.txt"
for i in /sys/devices/system/cpu/cpu4/cache/index*; do
    paste -d, "$i"/{level,type,size,coherency_line_size,shared_cpu_list}
done > "$dir/cache.csv"
flags=(-std=c11 -march=armv8.2-a -mtune=tsv110 -fno-lto -Wall -Wextra -Werror)
novec=(-fno-tree-loop-vectorize -fno-tree-slp-vectorize)
vec=(-ftree-loop-vectorize -ftree-slp-vectorize)
printf 'base: -O3 %s\nscalar: %s\nauto: %s\n' "${flags[*]}" "${novec[*]}" "${vec[*]}" > "$dir/flags.txt"
gcc "${flags[@]}" -O3 "${novec[@]}" -DPREFIX=scalar_ -c src/kernels.c -o "$bin/scalar.o"
gcc "${flags[@]}" -O3 "${vec[@]}" -DPREFIX=auto_ -fopt-info-vec-optimized="$dir/vectorization.txt" -c src/kernels.c -o "$bin/auto.o"
gcc "${flags[@]}" -O3 src/bench.c "$bin"/{scalar,auto}.o -o "$bin/bench"
san=(-O1 -fsanitize=undefined -fno-sanitize-recover=all)
gcc "${flags[@]}" "${san[@]}" "${novec[@]}" -DPREFIX=scalar_ -c src/kernels.c -o "$bin/scalar_ubsan.o"
gcc "${flags[@]}" "${san[@]}" "${vec[@]}" -DPREFIX=auto_ -c src/kernels.c -o "$bin/auto_ubsan.o"
gcc "${flags[@]}" "${san[@]}" src/bench.c "$bin"/{scalar,auto}_ubsan.o -o "$bin/ubsan"
sha256sum "$bin"/{ubsan,bench} src/*.c scripts/{plan.py,run.sh}
for kind in scalar auto; do
    for layout in aos soa; do
        for fields in 1 2 4 8; do
            symbol="${kind}_${layout}${fields}"
            objdump --no-show-raw-insn -d --disassemble="$symbol" "$bin/bench" |
                sed -n "/<$symbol>:/,/^$/p" >> "$dir/$kind.asm"
        done
    done
done
"${bind[@]}" "$bin/ubsan" check 2> "$dir/ubsan.txt"
cat "$dir/ubsan.txt"
python3 scripts/plan.py "$2" > "$dir/plan.txt"
"${bind[@]}" "$bin/bench" "$2" < "$dir/plan.txt" > "$dir/raw.csv" 2> "$dir/check.txt"
cat "$dir/check.txt"
wc -l "$dir/raw.csv"
uptime
date -Is
