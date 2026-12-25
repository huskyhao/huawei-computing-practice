"""Isolated startup and peak RSS. Each child opens one model once, then decodes a fixed clip."""

import argparse
from pathlib import Path
import json
import os
import random
import resource
import subprocess
import sys
from common import ROOT, MODELS, SEED, store


def probe(model):
    from asr import read_wave, Recognizer

    wave = read_wave(ROOT / "models/test/10026684690566417990.wav")
    before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    rec = Recognizer(model, 8)
    after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    first = rec.run(wave)
    print(
        json.dumps(
            dict(
                model=model,
                threads=8,
                before_kib=before,
                loaded_kib=after,
                max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                session_ns=rec.session_ns,
                load_ns=rec.load_ns,
                first_ns=first["total_ns"],
                text=first["text"],
            ),
            ensure_ascii=False,
        )
    )


def run(out):
    seed = random.Random(SEED + 3)
    rows = []
    for r in range(5):
        models = list(MODELS)
        seed.shuffle(models)
        for name in models:
            raw = subprocess.check_output([sys.executable, "-B", __file__, "--probe", name], text=True)
            item = json.loads(raw)
            item["round"] = r
            rows.append(item)
            print(item, flush=True)
    store(out, dict(cpus=sorted(os.sched_getaffinity(0)), rows=rows))


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--probe", choices=MODELS)
    args.add_argument("--out", type=Path, default=ROOT / "measurements/load.json")
    a = args.parse_args()
    if a.probe:
        probe(a.probe)
    else:
        run(a.out)
