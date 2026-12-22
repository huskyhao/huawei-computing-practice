#!/usr/bin/env bash
set -eo pipefail
source scripts/env.sh
if [[ ! -f .venv/bin/activate ]]; then
    "$UV" venv --python "$PYTHON" .venv
fi
"$UV" pip install --system-certs --only-binary=:all: --python .venv/bin/python -r requirements.txt
.venv/bin/python -c 'import sherpa_onnx as s, numpy; print(s.__version__, numpy.__version__)'
