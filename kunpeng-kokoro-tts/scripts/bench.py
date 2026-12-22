"""One request at a time, with one resident engine per thread count."""
import argparse
import csv
import ctypes
import glob
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import resource
import sys
import time

import numpy as np
import sherpa_onnx as so

from plan import TEXT, THREADS, SEED, TTS, SID, SPEED, SR
from voice import synthesize, synthesizer


def ort_version():
    class ApiBase(ctypes.Structure):
        _fields_ = [("get_api", ctypes.c_void_p),
                    ("version", ctypes.CFUNCTYPE(ctypes.c_char_p))]
    path = Path(so.__file__).parent / "lib" / "libonnxruntime.so"
    lib = ctypes.CDLL(str(path))
    lib.OrtGetApiBase.restype = ctypes.POINTER(ApiBase)
    return lib.OrtGetApiBase().contents.version().decode()


def main(dest, rounds):
    if rounds < 1:
        raise ValueError("rounds must be positive")
    dest.mkdir(parents=True)
    g = random.Random(SEED)
    meta = dict(threads=THREADS, sid=SID, speed=SPEED, rate=SR, text=TEXT,
                seed=SEED, rounds=rounds, warmups=1, affinity=sorted(os.sched_getaffinity(0)),
                machine=platform.machine(), kernel=platform.release(), python=platform.python_version(),
                numpy=np.__version__, sherpa_onnx=so.__version__, ort=ort_version(),
                model_sha256=hashlib.sha256(Path(TTS+"model.int8.onnx").read_bytes()).hexdigest(),
                start_load=os.getloadavg(), init_ns={})
    print(meta, flush=True)
    engines = {}
    for n in THREADS:
        engines[n], meta["init_ns"][n] = synthesizer(n)
        print(f"Loaded {n}, {meta['init_ns'][n]/1e9:.3f} s", flush=True)

    with (dest/"requests.csv").open("x", encoding="utf-8", newline="") as file:
        writer = None
        for r in range(rounds + 1):
            plan = [(n, k) for n in THREADS for k in TEXT]
            g.shuffle(plan)
            for slot, (n, key) in enumerate(plan):
                # Idle gap outside timing so that previous ORT workers can sleep.
                time.sleep(0.10)
                l1 = os.getloadavg()[0]
                row, blob = synthesize(engines[n], key)
                record = dict(round=r, slot=slot, threads=n, **row, load1=l1)
                if writer is None:
                    writer = csv.DictWriter(file, fieldnames=list(record))
                    writer.writeheader()
                writer.writerow(record)
                file.flush()
                print(r, slot, n, key, round(row["total_ns"]/1e9, 3),
                      row["frames"], row["digest"][:8], flush=True)
                (dest/f"r{r:02d}-{n}-{key}.wav").write_bytes(blob)
    meta.update(end_load=os.getloadavg(), max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                task_count=len(glob.glob("/proc/self/task/*")))
    (dest/"run.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    p.add_argument("--rounds", type=int, default=7)
    a = p.parse_args()
    main(a.directory, a.rounds)
