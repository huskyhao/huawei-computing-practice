#!/usr/bin/env bash
set -eo pipefail
source scripts/env.sh
if [[ ! -e .venv ]]; then "$UV" venv --python "$PYTHON" .venv; fi
"$UV" pip install --python .venv/bin/python --only-binary=:all: --system-certs -r requirements.txt
"$UV" pip check --python .venv/bin/python
.venv/bin/python -c 'import numpy, onnx, onnxruntime, soundfile, kaldi_native_fbank; print(onnxruntime.__version__, soundfile.__libsndfile_version__)'
