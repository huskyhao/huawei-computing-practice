#!/usr/bin/env bash
# Source from the project root. Use an existing CANN-compatible Python environment.
set -eo pipefail
source "${ASCEND_SETUP:-/usr/local/Ascend/ascend-toolkit/set_env.sh}"
if [[ -n "${EXPERIMENT_VENV:-}" ]]; then source "$EXPERIMENT_VENV/bin/activate"; fi
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 TE_PARALLEL_COMPILER=2 MAX_COMPILE_CORE_NUMBER=2
export PYTHONDONTWRITEBYTECODE=1
