#!/usr/bin/env bash
# Run in a fresh deployment directory, before activating any venv or sourcing CANN.
set -eo pipefail
umask 077
[[ "$(uname -m)" = aarch64 ]]
python3 -c 'import sys; assert sys.version_info[:2] == (3,10)'
[[ -f requirements-cann.txt && -f requirements-board.txt && -f models/x4.onnx ]]
[[ ! -e .deps && ! -e .board ]] || { echo "Use an unused deployment directory" >&2; exit 2; }
python3 -m venv --without-pip .board
if [[ -d wheels ]]; then
    export PIP_NO_INDEX=1 PIP_FIND_LINKS="$PWD/wheels"
fi
python3 -m pip install --disable-pip-version-check --no-deps --no-cache-dir --only-binary=:all: \
   --timeout 90 --retries 5 --require-hashes \
   --target .deps -r requirements-cann.txt -r requirements-board.txt
source .board/bin/activate
source scripts/env.sh
command -v atc
python -B -c 'import acl,numpy,PIL,onnxruntime as ort; print("OK",numpy.__version__,PIL.__version__,ort.__version__)'
