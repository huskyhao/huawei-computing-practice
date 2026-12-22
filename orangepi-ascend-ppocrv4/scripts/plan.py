"""Deterministic paired schedule and corpus scoring. Standard library only."""
from random import Random

SEED = 473109
BACKENDS = ("cpu1", "cpu3", "npu")
WIDTHS = (160, 320)
MODES = [(b, w) for b in BACKENDS for w in WIDTHS]
STAGES = ("pre", "write", "execute", "read", "decode")
FIELDS = ("round", "id", "slot", "backend", "width", "text") + STAGES + ("total",)


def schedule(ids, rounds):
    rng = Random(SEED)
    for r in range(rounds):
        for i in rng.sample(ids, len(ids)):
            for slot, (b, w) in enumerate(rng.sample(MODES, len(MODES))):
                yield r, i, slot, b, w


def edits(a, b):
    prev = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        nxt = [i]
        for j, y in enumerate(b, 1):
            nxt.append(min(prev[j]+1, nxt[-1]+1, prev[j-1]+(x != y)))
        prev = nxt
    return prev[-1]
