#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
mkdir -p logs
{ date -Iseconds; id; uname -a; uptime; lscpu; ps -u "$(id -un)" -o pid,etime,comm; cat /etc/os-release; } > logs/environment.txt
if command -v npu-smi >/dev/null; then npu-smi info >> logs/environment.txt; cat /usr/local/Ascend/ascend-toolkit/latest/version.cfg >> logs/environment.txt; fi
