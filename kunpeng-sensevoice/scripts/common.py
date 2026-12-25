"""File layout, paired sampling and transparent character scoring. Standard library only."""

import hashlib
import json
from pathlib import Path
import random
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
MODELS = {"fp32": "model.onnx", "int8": "model.int8.onnx"}
THREADS = (1, 2, 4, 8, 16)
CONFIGS = [(k, t) for k in MODELS for t in THREADS]
SEED = 40107
RATE = 16000


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def store(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def normalize(text):
    return "".join(
        c for c in unicodedata.normalize("NFKC", text).casefold() if unicodedata.category(c)[0] in "LN"
    )


def distance(ref, hyp):
    row = list(range(len(hyp) + 1))
    for i, a in enumerate(ref, 1):
        out = [i]
        for j, b in enumerate(hyp, 1):
            out.append(min(row[j] + 1, out[j - 1] + 1, row[j - 1] + (a != b)))
        row = out
    return row[-1]


def group(ref):
    return "han" if all("\u4e00" <= c <= "\u9fff" for c in ref) else "mixed"


def selected(items, n=16):
    # One record from the centre of each duration quantile, ties broken by TSV order.
    by_length = sorted(items, key=lambda item: (item["samples"], item["id"]))
    return [by_length[(2 * i + 1) * len(items) // (2 * n)]["id"] for i in range(n)]


def order(ids, rounds, warmups):
    rng = random.Random(SEED)
    for r in range(-warmups, rounds):
        sequence = ids.copy() if r >= 0 else [ids[(r + warmups) % len(ids)]]
        rng.shuffle(sequence)
        for i in sequence:
            configs = list(CONFIGS)
            rng.shuffle(configs)
            for model, threads in configs:
                yield r, i, model, threads
