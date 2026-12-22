#!/usr/bin/env bash
set -eo pipefail
source "${ASCEND_SETUP:-/usr/local/Ascend/ascend-toolkit/set_env.sh}"
if [[ -n "${EXPERIMENT_VENV:-}" ]]; then source "$EXPERIMENT_VENV/bin/activate"; fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export TE_PARALLEL_COMPILER=2 MAX_COMPILE_CORE_NUMBER=2 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/.deps:${PYTHONPATH:-}"
