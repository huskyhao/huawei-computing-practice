#!/usr/bin/env bash
# Run after build.py. First test a fresh pilot, then a fresh formal run.
set -eo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
umask 077
label=${1:?Usage: bash scripts/measure.sh LABEL ROUNDS REPEATS WARMUP}
rounds=${2:?rounds}
repeats=${3:?repeats}
warmup=${4:?warmup}
cpu=${CPU:-2}
[[ "$label" =~ ^[a-zA-Z0-9_-]+$ ]]
mkdir -p logs
if [[ -e "measurements/$label" || -e "logs/$label.log" ]]; then
    echo "Label $label exists. Choose a different label." >&2
    exit 1
fi
{
    date -Is
    id -un
    uname -mr
    python -V
    uptime
    npu-smi info
    echo "taskset -c $cpu python scripts/benchmark.py --label $label --rounds $rounds --repeats $repeats --warmup $warmup"
    taskset -c "$cpu" python -u scripts/benchmark.py --label "$label" \
        --rounds "$rounds" --repeats "$repeats" --warmup "$warmup"
    python scripts/analyze.py --label "$label"
    python scripts/analyze.py --label "$label" --check > /dev/null
    python scripts/verify_outputs.py --label "$label"
    npu-smi info
    date -Is
} 2>&1 | tee "logs/$label.log"
