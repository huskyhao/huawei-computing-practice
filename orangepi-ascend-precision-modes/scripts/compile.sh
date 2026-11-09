#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
source /usr/local/Ascend/ascend-toolkit/set_env.sh
: "${EXPERIMENT_VENV:=$HOME/hw/ascend310b-digits-onnx-om/.venv}"
source "$EXPERIMENT_VENV/bin/activate"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 TE_PARALLEL_COMPILER=2 MAX_COMPILE_CORE_NUMBER=2
python scripts/compile_models.py 2>&1 | tee logs/compile.log
