#!/usr/bin/env bash
set -euo pipefail
source scripts/env.sh
mkdir -p logs private
test -x "$BS_ORIGINAL"
test ! -e "$BISHENG"
mkdir -p "$(dirname "$BISHENG")"
readelf -l "$BS_ORIGINAL" | grep interpreter
readelf -d "$BS_ORIGINAL" | grep -E 'NEEDED|RPATH|RUNPATH'
patchelf --set-interpreter "$LOADER" --set-rpath "$TOOL_BASE/usr/local/lib:$GCC_RT:$ZLIB_RT:$GLIBC_DIR" --output "$BISHENG" "$BS_ORIGINAL"
chmod u+x "$BISHENG"
bs=("$BISHENG")
{
    printf "%s\n" "$BISHENG" "$GCC" "$LOADER" "$BS_RESOURCE"
    sha256sum "$BS_ORIGINAL" "$BISHENG" "$GCC" "$LOADER" "$BIN_DIR/ld" "$BIN_DIR/as" "$BIN_DIR/ar"
    readelf -l "$BISHENG" | grep interpreter
    readelf -d "$BISHENG" | grep -E 'NEEDED|RPATH|RUNPATH'
    "$LOADER" --list "$BISHENG"
    "${bs[@]}" -v
    "${bs[@]}" -dumpmachine
    "$GCC" -v
    "$GCC" -dumpmachine
    "$LOADER" --version
    "$BIN_DIR/ld" --version
    make --version
    cat /proc/sys/kernel/perf_event_paranoid
    command -v perf || echo "perf CLI unavailable"
    for t in gcc bs; do
        mkdir "private/abi-$t"
        (
            cd "private/abi-$t"
            make -f "$LAB/scripts/zstd.mk" TOOL="$t" OPT=2 probe
            readelf -p .comment probe.o
            readelf -l probe | grep interpreter
            readelf -d probe | grep NEEDED
            "$LOADER" --list ./probe
            ./probe
        )
    done
} >logs/identity.log 2>&1
grep -iE 'BiSheng Enterprise|front end|version 14.3.0|Target:|GNU ld' logs/identity.log | cut -c1-180
grep -q 'BiSheng Enterprise 4.2.0.B009' logs/identity.log
test ! -e private/driver.o || exit 0
"$GCC" -B"$BIN_DIR/" -std=gnu11 -O2 -fPIE -march=armv8.2-a -isystem "$GLIBC_INC" -I"$SRC/lib" -c scripts/driver.c -o private/driver.o
sha256sum private/driver.o
