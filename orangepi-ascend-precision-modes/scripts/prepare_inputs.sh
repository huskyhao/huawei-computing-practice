#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${BASELINE_DIR:=$HOME/hw/ascend310b-resource-reuse-20261104}"
for name in digits_b32.onnx test_data.npz weights.npz; do
 test ! -e "models/$name"
 cp "$BASELINE_DIR/models/$name" "models/$name"
done
sha256sum models/digits_b32.onnx models/test_data.npz models/weights.npz
