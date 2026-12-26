# Source from project root. Only the current shell and its children are affected.
set -eo pipefail
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1700000000 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
export CCACHE_DISABLE=1
unset CFLAGS CPPFLAGS LDFLAGS CXXFLAGS MAKEFLAGS LD_PRELOAD LD_LIBRARY_PATH CPATH C_INCLUDE_PATH LIBRARY_PATH GCC_EXEC_PREFIX COMPILER_PATH ZSTD_NBTHREADS ZSTD_CLEVEL
if [[ -d /nix/store ]]; then
    select_tool() {
        local match
        for match in /nix/store/*-"$1"/"$2"; do
            if [[ -e $match ]]; then printf "%s\n" "$match"; return 0; fi
        done
        echo "Need $1/$2 or an explicit path in the environment" >&2
        return 1
    }
    export CORPUS_CC="${CORPUS_CC:-$(select_tool gcc-wrapper-14.3.0 bin/gcc)}"
    support=$(dirname "$(dirname "$CORPUS_CC")")/nix-support
    export GLIBC_DIR=$(cat "$support/orig-libc")/lib GLIBC_INC=$(cat "$support/orig-libc-dev")/include
    export GCC=$(cat "$support/orig-cc")/bin/gcc
    export GCC_RT=$(dirname "$(select_tool gcc-14.3.0-lib lib/libgcc_s.so.1)")
    export ZLIB_RT=$(dirname "$(select_tool zlib-1.3.1 lib/libz.so.1)")
    export BIN_DIR=$(dirname "$(select_tool binutils-2.44 bin/ld)")
    export PATH="$BIN_DIR:$(dirname "$(select_tool python3-3.12.10 bin/python3)"):$(dirname "$(select_tool gnumake-4.4.1 bin/make)"):$(dirname "$(select_tool numactl-2.0.18 bin/numactl)"):$PATH"
else
    export CORPUS_CC="${CORPUS_CC:-$(command -v gcc)}" GCC="${GCC:-$(command -v gcc)}"
    export GLIBC_DIR="${GLIBC_DIR:-$(dirname "$("$GCC" -print-file-name=Scrt1.o)")}" GLIBC_INC=/usr/include
    export GCC_RT=$(dirname "$("$GCC" -print-file-name=libgcc_s.so.1)")
    export ZLIB_RT="${ZLIB_RT:-/usr/lib/aarch64-linux-gnu}"
    export BIN_DIR=$(dirname "$(command -v ld)")
fi
export TOOL_BASE="${TOOL_BASE:-$PWD/toolchain}"
export BS_ORIGINAL="${BS_ORIGINAL:-$TOOL_BASE/usr/local/bin/clang}"
export BS_RESOURCE="${BS_RESOURCE:-$(dirname "$BS_ORIGINAL")/../lib/clang/17}"
export BISHENG="$PWD/private/bs/bin/clang"
export LOADER="${LOADER:-$GLIBC_DIR/ld-linux-aarch64.so.1}"
export LIBGCC_DIR=$(dirname "$("$GCC" -print-libgcc-file-name)")
export SRC="$PWD/downloads/zstd-1.5.7"
export LAB="$PWD"
export PYTHONUTF8=1
test -x "$LOADER" && test -x "$GCC" && test -x "$BIN_DIR/ld"
