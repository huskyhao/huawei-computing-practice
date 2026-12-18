"""Randomized order control. All scans use the auto-vectorization build."""
from itertools import product
from random import Random
import sys


def batches(mode):
    rounds, big, rows_per_batch = {"pilot": (1, 131072, 131072),
                                   "formal": (11, 4194304, 8388608)}[mode]
    rng = Random(73192)
    for r in range(1, rounds+1):
        cells = list(product((4096, big), range(2), range(2)))
        rng.shuffle(cells)
        for slot, (n, l, flat) in enumerate(cells, 1):
            yield r, slot, n, l, flat, rows_per_batch // n


if __name__ == "__main__":
    for row in batches(sys.argv[1]):
        print(*row)
