#!/usr/bin/env bash
# Additional 64-byte-only experiment. Same driver and four packets per call.
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C
if [[ $# != 2 || ! "$1" =~ ^[a-zA-Z0-9_-]+$ || ! "$2" =~ ^(pilot|formal)$ ]]; then
    echo 'usage: bash scripts/run64.sh NEW_LABEL pilot|formal' >&2
    exit 2
fi
dir="measurements/$1"
bin="build/$1"
mkdir -p measurements build logs
mkdir "$dir"
mkdir "$bin"
exec > >(tee "logs/$1.log") 2>&1
set -x
date -Is
id -un
uname -srm
uptime
gcc --version
bind=(numactl --physcpubind=4 --membind=0)
"${bind[@]}" numactl --show
echo "$2" > "$dir/mode.txt"
flags=(-std=c11 -march=armv8.2-a+crc -mtune=tsv110 -fno-lto -Wall -Wextra -Werror)
printf '%s\n' "-O3 ${flags[*]}" > "$dir/flags.txt"
gcc -O3 "${flags[@]}" src/bench.c src/specialize.c -o "$bin/bench"
gcc -O1 "${flags[@]}" -fsanitize=undefined -fno-sanitize-recover=all src/bench.c src/specialize.c -o "$bin/ubsan"
sha256sum "$bin/bench" "$bin/ubsan" src/*.c scripts/run64.sh scripts/plan.py
for symbol in serial4 interleave4; do
    objdump --no-show-raw-insn -d --disassemble="$symbol" "$bin/bench" |
        sed -n "/<$symbol>:/,/^$/p" > "$dir/$symbol.asm"
    test -s "$dir/$symbol.asm"
done
"${bind[@]}" "$bin/ubsan" --check 2> "$dir/ubsan.txt"
cat "$dir/ubsan.txt"
# Keep original randomization and original slot IDs.
python3 scripts/plan.py "$2" | awk '$3==64 && $4>=3' > "$dir/plan.txt"
"${bind[@]}" "$bin/bench" < "$dir/plan.txt" > "$dir/raw.csv" 2> "$dir/check.txt"
cat "$dir/check.txt"
wc -l "$dir/raw.csv"
uptime
date -Is
