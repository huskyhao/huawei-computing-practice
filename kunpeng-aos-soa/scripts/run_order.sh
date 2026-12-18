#!/usr/bin/env bash
# Compile the additional driver against the original kernel objects.
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C
if [[ $# != 2 || ! "$1" =~ ^[a-zA-Z0-9_-]+$ || ! "$2" =~ ^[a-zA-Z0-9_-]+$ ]]; then
    echo 'usage: bash scripts/run_order.sh NEW_LABEL BASE_LABEL' >&2
    exit 2
fi
base="build/$2"
dir="measurements/$1"
bin="build/$1"
mode=$(cat "measurements/$2/mode.txt")
mkdir "$dir"
mkdir "$bin"
exec > >(tee "logs/$1.log") 2>&1
set -x
date -Is
id -un
uptime
gcc --version
bind=(numactl --physcpubind=4 --membind=0)
"${bind[@]}" numactl --show
echo "$mode" > "$dir/mode.txt"
echo "$2" > "$dir/base.txt"
flags=(-std=c11 -march=armv8.2-a -mtune=tsv110 -fno-lto -Wall -Wextra -Werror)
gcc "${flags[@]}" -O3 src/order.c "$base"/{scalar,auto}.o -o "$bin/order"
gcc "${flags[@]}" -O1 -fsanitize=undefined -fno-sanitize-recover=all src/order.c "$base"/{scalar,auto}_ubsan.o -o "$bin/ubsan"
sha256sum "$base"/{scalar,auto}.o "$bin"/{ubsan,order} src/*.c scripts/{order_plan.py,run_order.sh}
for symbol in auto_aos8 auto_soa8 auto_soa1; do
    objdump --no-show-raw-insn -d --disassemble="$symbol" "$bin/order" |
        sed -n "/<$symbol>:/,/^$/p" >> "$dir/auto.asm"
done
"${bind[@]}" "$bin/ubsan" check 2> "$dir/ubsan.txt"
cat "$dir/ubsan.txt"
python3 scripts/order_plan.py "$mode" > "$dir/plan.txt"
"${bind[@]}" "$bin/order" "$mode" < "$dir/plan.txt" > "$dir/raw.csv" 2> "$dir/check.txt"
cat "$dir/check.txt"
wc -l "$dir/raw.csv"
uptime
date -Is
