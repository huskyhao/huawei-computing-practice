#!/usr/bin/env bash
set -eo pipefail
source scripts/env.sh
export PYTHONOPTIMIZE=0
[[ "$1" =~ ^[A-Za-z0-9_-]+$ ]]
[[ ! -e "logs/$1.log" ]]
mkdir -p logs
{
    uptime
    npu-smi info
    npu-smi info -t health -i 0 -c 0
    free -m
    python -u scripts/bench.py "$@"
    npu-smi info
    uptime
} 2>&1 | tee "logs/$1.log"
