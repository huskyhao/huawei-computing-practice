#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${BASELINE_DIR:=$HOME/hw/ascend310b-resource-reuse-20261104}"
mkdir -p models
for name in digits_b32.om test_data.npz; do
    test ! -e "models/$name"
    cp "$BASELINE_DIR/models/$name" "models/$name"
done
sha256sum models/digits_b32.om models/test_data.npz
