"""Measure in fresh subprocesses. The parent only plans, checks resources and records failures."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import shutil
import subprocess
import sys
import time

from plan import plan, SAMPLES
from fetch import ROOT, digest


def guard():
    def query(field):
        return subprocess.check_output(["npu-smi","info","-t",field,"-i","0","-c","0"],text=True)
    mem = int(re.search(r"MemAvailable:\s+(\d+)",Path("/proc/meminfo").read_text())[1])
    temp = int(re.search(r"Temperature.*?:\s*(\d+)",query("temp"))[1])
    free = shutil.disk_usage("/var/log").free
    health = re.findall(r"Error Code\s*:\s*(\w+)",query("health"))
    if (temp >= 75 or mem < 3*1024**2 or free < 8*1024**2 or
            shutil.disk_usage(ROOT).free < 2*1024**3 or set(health) - {"80E3A203", "0"}):
        raise RuntimeError((temp, mem, free, health))
    return dict(temp_c=temp, available_kib=mem, log_free=free, health=health)


def photo_path(name):
    return ROOT/"assets/input.png" if name=="board" else ROOT/f"assets/photos/{name}.png"


def run_block(dest, idx, block, mode):
    from engine import CPU, NPU
    from upscale import process
    import io
    from PIL import Image
    thread_count = 2
    key, backend = block["key"], block["backend"]
    whole = isinstance(key, str)
    pad = 0 if whole else key
    side = 128+2*pad
    h,w = {"board":(240,320),"photos":(192,256)}.get(key,(side,side))
    names = block["samples"]
    loaded = {s:photo_path(s).read_bytes() for s in set(names)}
    steps = []
    snapshots = {}
    with ExitStack() as stack:
        model = NPU(stack,h,w) if backend=="npu" else CPU(thread_count)
        for i, name in enumerate(names[:2]+names):
            data, record = process(loaded[name], model, pad, whole=whole)
            record.update(name=name, index=i, warm=i<min(2,len(names)))
            steps.append(record)
            if not record["warm"] and mode!="formal":
                snapshots[name] = data
        report = dict(block=idx, order=block, model=model.evidence, affinity=sorted(os.sched_getaffinity(0)),
                      calls=model.calls, steps=steps, peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    for name,data in snapshots.items():
        expected = (1280,960) if name=="board" else (1024,768)
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            assert im.size==expected and im.mode=="RGB"
        tag = "full" if whole else str(pad)
        with (dest/"images"/f"{backend}_{tag}_{name}.png").open("xb") as f:
            f.write(data)
    with (dest/f"block{idx:03d}.json").open("x") as f:
        print(json.dumps(report, separators=(",", ":")),file=f)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["pilot","quality","formal"])
    parser.add_argument("out", type=Path)
    parser.add_argument("--block", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    blocks = list(plan(args.mode))
    if args.block is not None:
        run_block(args.out,args.block,blocks[args.block],args.mode)
        return
    inputs = {name:digest(photo_path(name)) for name in SAMPLES}
    reference = json.loads((ROOT/"measurements/prepared.json").read_text())
    assert all(inputs[k] == v["lr"] for k,v in reference.items())
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/"images").mkdir()
    (args.out/"inputs.json").write_text(json.dumps(inputs,indent=2)+"\n")
    with (args.out/"health.jsonl").open("x") as log:
        for idx,block in enumerate(blocks):
            status = guard()
            print(json.dumps(dict(block=idx,**status)),file=log,flush=True)
            start = time.monotonic()
            subprocess.run([sys.executable,"-B",__file__,args.mode,str(args.out),"--block",str(idx)],check=True)
            print(idx+1,len(blocks),block["backend"],block["key"],status["temp_c"],
                  round(time.monotonic()-start,3),flush=True)
        print(json.dumps(dict(block=len(blocks),**guard())),file=log,flush=True)
    print("completed",args.mode,flush=True)


if __name__=="__main__":
    main()
