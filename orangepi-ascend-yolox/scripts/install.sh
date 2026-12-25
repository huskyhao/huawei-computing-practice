#!/usr/bin/env bash
set -eo pipefail
source scripts/env.sh
python -m pip install --no-deps --no-cache-dir --only-binary=:all: --target .deps -r requirements.txt
python -c 'import acl, onnx, onnxruntime, cv2, numpy; print(onnx.__version__, onnxruntime.__version__, cv2.__version__, numpy.__version__)'
