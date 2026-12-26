"""Specialize a dynamic NCHW ONNX file to one or several static Ascend310B1 OM files."""
import argparse
import os
import json
import subprocess
import time
from fetch import ROOT, digest


def build(shape):
    h, w = map(int, shape.split("x"))
    prefix = f"x4_{h}x{w}"
    run = ROOT / "logs" / ("atc_" + prefix)
    source = ROOT / "models" / "x4.onnx"
    output = source.with_name(prefix + ".om")
    record = ROOT / "measurements" / (prefix + ".json")
    if output.exists() or record.exists():
        raise FileExistsError(prefix)
    sha = digest(source)
    if sha != json.loads(record.with_name("export.json").read_text())["onnx_sha256"]:
        raise ValueError("ONNX differs from export")
    cmd = ["atc", "--model=../../models/x4.onnx", "--framework=5", "--input_format=NCHW",
           f"--input_shape=rgb:1,3,{h},{w}", "--soc_version=Ascend310B1", f"--output=../../models/{prefix}"]
    # multiprocessing creates a Unix socket below TMPDIR. Leave space for its suffix.
    tmp = run / "tmp"
    if len(os.fsencode(tmp)) > 74:
        tmp = ROOT / f".t{h}x{w}"
    if len(os.fsencode(tmp)) > 74:
        raise ValueError("ATC needs a shorter project path for its Unix sockets")
    run.mkdir(parents=True, exist_ok=False)
    print(" ".join(cmd), flush=True)
    env = dict(os.environ, TE_PARALLEL_COMPILER="1", MAX_COMPILE_CORE_NUMBER="1")
    for var, sub in [("ASCEND_WORK_PATH", "work"), ("ASCEND_CACHE_PATH", "cache"), ("TMPDIR", "tmp")]:
        folder = tmp if var=="TMPDIR" else run / sub
        folder.mkdir(mode=0o700)
        env[var] = str(folder)
    with (run / "atc.log").open("x") as log:
        t = time.perf_counter_ns()
        rc = subprocess.run(cmd, cwd=run, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
        elapsed = time.perf_counter_ns() - t
    if rc or not output.is_file():
        raise RuntimeError(f"ATC rc={rc}, see {run}/atc.log")
    data = dict(argv=cmd, cwd=f"logs/{run.name}", atc_rc=rc, ns=elapsed, onnx_sha256=sha,
                om_sha256=digest(output), om_bytes=output.stat().st_size, height=h, width=w)
    record.write_text(json.dumps(data, indent=2) + "\n")
    print(prefix, "OK", data["om_sha256"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("shapes", nargs="+", help="HxW for each model, e.g. 160x160")
    for shape in parser.parse_args().shapes:
        build(shape)
