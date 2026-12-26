# Source from the project root after activating the CANN-compatible virtualenv.
set -eo pipefail
source "${ASCEND_SETUP:-/usr/local/Ascend/ascend-toolkit/set_env.sh}"
export PYTHONPATH="$PWD/.deps:${PYTHONPATH:-}"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export TE_PARALLEL_COMPILER=1 MAX_COMPILE_CORE_NUMBER=1
