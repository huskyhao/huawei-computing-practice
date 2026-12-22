# Source this from the project root. Nix store paths may be overridden.
set -eo pipefail
if [[ -e /etc/NIXOS ]]; then
    p=(/nix/store/*-python3-3.12.10/bin/python3)
    u=(/nix/store/*-uv-0.11.21/bin/uv)
    g=(/nix/store/*-gcc-14.3.0-lib/lib)
    z=(/nix/store/*-zlib-1.3.1/lib)
    export PYTHON="${PYTHON:-${p[0]}}"
    export UV="${UV:-${u[0]}}"
    export LD_LIBRARY_PATH="${CXX_LIB:-${g[0]}}:${ZLIB_LIB:-${z[0]}}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
else
    export PYTHON="${PYTHON:-python3}" UV="${UV:-uv}"
fi
export UV_CACHE_DIR="$PWD/.uv-cache" UV_NO_MANAGED_PYTHON=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ -f .venv/bin/activate ]]; then source .venv/bin/activate; fi
