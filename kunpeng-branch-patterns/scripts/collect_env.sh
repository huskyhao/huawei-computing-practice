#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
mkdir -p logs
{ date -Iseconds; id; uname -a; uptime; lscpu; ps -u "$(id -un)" -o pid,etime,comm; } > logs/environment.txt
if command -v npu-smi >/dev/null; then npu-smi info >> logs/environment.txt; fi
