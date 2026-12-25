"""Produce a small, explicitly selected technical record for publication."""

from importlib.metadata import version
import os
from pathlib import Path
import platform
import re
import subprocess
from common import ROOT, store


def output(*args):
    return subprocess.check_output(args, env=dict(os.environ, LC_ALL="C"), text=True).strip()


if __name__ == "__main__":
    cpu = {
        k.strip(): v.strip()
        for k, v in (line.split(":", 1) for line in output("lscpu").splitlines() if ":" in line)
    }
    tool = output(os.environ.get("UV", "uv"), "--version").split()[1]
    env = dict(
        os=platform.freedesktop_os_release()["PRETTY_NAME"],
        kernel=platform.release(),
        arch=platform.machine(),
        cpu=cpu["Model name"],
        sockets=int(cpu["Socket(s)"]),
        cpus=int(cpu["CPU(s)"]),
        cores_per_socket=int(cpu["Core(s) per socket"]),
        threads_per_core=int(cpu["Thread(s) per core"]),
        numa_nodes=int(cpu["NUMA node(s)"]),
        node_cpus=[cpu[f"NUMA node{i} CPU(s)"] for i in range(int(cpu["NUMA node(s)"]))],
        permitted=sorted(os.sched_getaffinity(0)),
        features=[s for s in cpu["Flags"].split() if s in ("asimd", "asimddp", "sve", "fp", "atomics")],
        python=platform.python_version(),
        compiler=platform.python_compiler().split()[0:2],
        python_glibc=platform.libc_ver()[1],
        uv=tool,
        taskset=output("taskset", "--version").split()[-1],
        memory_kib=int(re.search(r"MemTotal:\s+(\d+)", Path("/proc/meminfo").read_text())[1]),
        packages={
            x: version(x)
            for x in (
                "soundfile",
                "numpy",
                "onnx",
                "onnxruntime",
                "kaldi-native-fbank",
                "ml-dtypes",
                "protobuf",
                "packaging",
                "flatbuffers",
                "typing-extensions",
                "cffi",
                "pycparser",
            )
        },
    )
    print(env)
    store(ROOT / "measurements/environment.json", env)
