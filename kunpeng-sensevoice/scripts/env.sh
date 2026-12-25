#!/usr/bin/env bash
# Run from this project's root. Override tool paths for other Nix closures.
set -eo pipefail
if [[ -e /etc/NIXOS ]]; then
    py=(/nix/store/*-python3-3.12.10/bin/python3)
    uv_bin=(/nix/store/*-uv-0.11.21/bin/uv)
    gcc_lib=(/nix/store/*-gcc-14.3.0-lib/lib)
    zlib=(/nix/store/*-zlib-1.3.1/lib)
    export PYTHON="${PYTHON:-${py[0]}}" UV="${UV:-${uv_bin[0]}}"
    export LD_LIBRARY_PATH="${CXX_LIB:-${gcc_lib[0]}}:${ZLIB_LIB:-${zlib[0]}}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
else
    export PYTHON="${PYTHON:-python3}" UV="${UV:-uv}"
fi
export UV_CACHE_DIR="$PWD/.uv-cache" UV_NO_MANAGED_PYTHON=1
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
if [[ -f .venv/bin/activate ]]; then source .venv/bin/activate; fi
