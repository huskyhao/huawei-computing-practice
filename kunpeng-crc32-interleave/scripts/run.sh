#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C
if [[ $# != 2 || ! "$1" =~ ^[a-zA-Z0-9_-]+$ || ! "$2" =~ ^(pilot|formal)$ ]]; then
    echo 'usage: bash scripts/run.sh NEW_LABEL pilot|formal' >&2
    exit 2
fi
dir="measurements/$1"
mkdir -p measurements logs build
mkdir "$dir"
mkdir "build/$1"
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
python3 -c 'import zlib; print(zlib.ZLIB_RUNTIME_VERSION)'
numactl --version
bind=(numactl --physcpubind=4 --membind=0)
"${bind[@]}" numactl --show
bin="build/$1"
echo "$2" > "$dir/mode.txt"
flags=(-std=c11 -march=armv8.2-a+crc -mtune=tsv110 -fno-lto -Wall -Wextra -Werror)
printf '%s\n' "-O3 ${flags[*]}" > "$dir/flags.txt"
gcc -O3 "${flags[@]}" src/bench.c src/crc.c -o "$bin/bench"
gcc -O1 "${flags[@]}" -fsanitize=undefined -fno-sanitize-recover=all src/bench.c src/crc.c -o "$bin/ubsan"
sha256sum "$bin/bench" "$bin/ubsan" src/*.c scripts/run.sh scripts/plan.py
for symbol in byte_table hw_byte hw_word serial4 interleave4; do
    objdump --no-show-raw-insn -d --disassemble="$symbol" "$bin/bench" |
        sed -n "/<$symbol>:/,/^$/p" > "$dir/$symbol.asm"
    test -s "$dir/$symbol.asm"
done
"${bind[@]}" "$bin/ubsan" --check 2> "$dir/ubsan.txt"
cat "$dir/ubsan.txt"
python3 scripts/plan.py "$2" > "$dir/plan.txt"
"${bind[@]}" "$bin/bench" < "$dir/plan.txt" > "$dir/raw.csv" 2> "$dir/check.txt"
cat "$dir/check.txt"
wc -l "$dir/raw.csv"
uptime
date -Is
