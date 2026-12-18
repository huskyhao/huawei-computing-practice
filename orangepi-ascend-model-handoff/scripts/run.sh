#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
label="${1:?usage: bash scripts/run.sh label [benchmark options]}"
shift
[[ "$label" =~ ^[A-Za-z0-9_-]+$ ]] || exit 2
mkdir -p logs
if [[ -e "logs/$label.log" || -e "measurements/$label" ]]; then
    echo "Choose a fresh label" >&2
    exit 1
fi
{
    date -Is
    id -un
    npu-smi info
    taskset -c "${CPU_ID:-2}" python -u scripts/benchmark.py --label "$label" "$@"
    npu-smi info
    date -Is
} 2>&1 | tee "logs/$label.log"
