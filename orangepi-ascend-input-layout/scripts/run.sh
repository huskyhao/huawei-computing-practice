#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
source /usr/local/Ascend/ascend-toolkit/set_env.sh
: "${EXPERIMENT_VENV:=$HOME/hw/ascend310b-digits-onnx-om/.venv}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p logs
"$EXPERIMENT_VENV/bin/python" scripts/benchmark.py "$@" 2>&1 | tee logs/latest-run.log
