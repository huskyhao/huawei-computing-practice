"""Shared plan for inference and offline verification."""

import hashlib
import json
import random
from zipfile import ZipFile
from fetch import ROOT

VARIANTS = ("nano", "tiny")
PATHS = ("cpu1", "cpu3", "npu_dense", "npu")
CONFIGS = [(m, b) for m in VARIANTS for b in PATHS]
SEED = 31643
STAGES = ("decode", "pre", "feed", "infer", "read", "post")
SAMPLES = {"coffee": 47, "chelsea": 17}


def store(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def read(path):
    return json.loads(path.read_text("utf-8"))


def fingerprint(boxes):
    return hashlib.sha256(json.dumps(boxes, separators=(",", ":")).encode()).hexdigest()


def data():
    with ZipFile(ROOT / "models/annotations_trainval2017.zip") as z:
        desc = json.loads(z.read("annotations/instances_val2017.json"))
    return desc


def ids_for_bench(ids, count=48):
    return random.Random(SEED).sample(sorted(ids), count)


def order(ids, rounds, warmups):
    rng = random.Random(SEED + 1)
    for r in range(-warmups, rounds):
        images = [ids[(r + warmups) % len(ids)]] if r < 0 else ids[:]
        rng.shuffle(images)
        for image in images:
            sequence = list(CONFIGS)
            rng.shuffle(sequence)
            for variant, backend in sequence:
                yield r, image, variant, backend
