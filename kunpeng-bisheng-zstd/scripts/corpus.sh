#!/usr/bin/env bash
# One fixed, out-of-tree CPython build supplies .o files to ALL compression groups.
set -euo pipefail
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1700000000 PYTHONHASHSEED=0
root=$PWD
test -d downloads/Python-3.13.5
mkdir -p logs
mkdir corpus
mkdir corpus/obj
(
  cd corpus/obj
  export CC="$CORPUS_CC"
  export CFLAGS="-O2 -g -march=armv8.2-a -ffile-prefix-map=$root=/lab -fdebug-prefix-map=$root=/lab"
  export CFLAGS_NODIST="-fno-lto"
  export CONFIG_SITE=/dev/null
  ../../downloads/Python-3.13.5/configure --without-ensurepip --without-lto --disable-shared
  make -j6 python
  ./python -V
) > logs/corpus-build.log 2>&1
python3 scripts/corpus.py
