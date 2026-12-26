#!/usr/bin/env bash
# Archive one local source tree and extract it into a NEW, separate directory.
set -euo pipefail
umask 077
if [[ $# -ne 2 ]]; then
    echo "Usage: bash scripts/roundtrip.sh SOURCE_DIR NEW_OUTPUT_DIR" >&2
    exit 2
fi
tree=$(realpath -e -- "$1")
dest=$(realpath -m -- "$2")
test -d "$tree"
[[ $dest != "$tree" && $dest != "$tree/"* && $tree != / ]]
encoder=${ENCODER:-private/build/bs3/zstd}
decoder=${DECODER:-private/build/gcc3/zstd}
test -x "$encoder" && test -x "$decoder"
mkdir -- "$dest"
mkdir -- "$dest/files"
tar -C "$tree" -cf "$dest/src.tar" .
"$encoder" -q -3 -T8 -B1M "$dest/src.tar" -o "$dest/src.tar.zst"
"$decoder" -qt --single-thread "$dest/src.tar.zst"
"$decoder" -qd --single-thread "$dest/src.tar.zst" -o "$dest/restore.tar"
cmp "$dest/src.tar" "$dest/restore.tar"
tar -C "$dest/files" -xf "$dest/restore.tar"
diff -qr --no-dereference -- "$tree" "$dest/files"
(cd "$dest" && sha256sum src.tar src.tar.zst restore.tar)
echo "PASS: compressed stream, restored tar and tree"
