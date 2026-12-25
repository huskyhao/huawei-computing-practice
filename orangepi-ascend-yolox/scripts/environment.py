"""Capture whitelisted versions only. Leave the original system logs outside the public tree."""

from importlib.metadata import version
import os
import platform
import re
import subprocess
from pathlib import Path
from plan import ROOT, store


if __name__ == "__main__":
    home = Path(os.environ["ASCEND_TOOLKIT_HOME"])
    info = (home / "aarch64-linux/ascend_toolkit_install.info").read_text()
    smi = subprocess.check_output(["npu-smi", "info"], text=True)
    health = subprocess.check_output(
        ["npu-smi", "info", "-t", "health", "-i", "0", "-c", "0"], text=True
    )
    env = dict(
        board=Path("/proc/device-tree/model").read_text().strip("\x00\n"),
        os=platform.freedesktop_os_release()["PRETTY_NAME"],
        kernel=platform.release(),
        arch=platform.machine(),
        cpus=os.cpu_count(),
        permitted=sorted(os.sched_getaffinity(0)),
        memory_kib=int(re.search(r"MemTotal:\s+(\d+)", Path("/proc/meminfo").read_text())[1]),
        python=platform.python_version(),
        compiler=platform.python_compiler().split()[:2],
        glibc=platform.libc_ver()[1],
        cann=re.search(r"^version=(.*)$", info, re.M)[1],
        npu_smi=re.search(r"npu-smi\s+([\d.]+)", smi)[1],
        health=re.search(r"Health Status\s*:\s*(\w+)", health)[1],
        alarms=re.findall(r"Error Code\s*:\s*([A-F0-9]+)", health),
        packages={
            x: version(x)
            for x in (
                "numpy",
                "onnx",
                "onnxruntime",
                "opencv-python-headless",
                "protobuf",
                "sympy",
                "mpmath",
                "packaging",
                "flatbuffers",
                "coloredlogs",
                "humanfriendly",
            )
        },
    )
    print(env)
    store(ROOT / "measurements/environment.json", env)
