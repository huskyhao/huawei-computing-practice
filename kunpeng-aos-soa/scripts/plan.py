"""Balanced randomized schedule. Pair by round, row count, build and field count."""
from itertools import product
from random import Random
import sys

SEED = 73191
BUILDS = ('scalar', 'auto')
LAYOUTS = ('aos', 'soa')
FIELDS = (1, 2, 4, 8)


def batches(mode):
    rounds, big, rows_per_batch = {"pilot": (1, 131072, 131072),
                                   "formal": (11, 4194304, 8388608)}[mode]
    rng = Random(SEED)
    for r in range(1, rounds+1):
        cells = list(product((4096, big), range(2), range(2), range(4)))
        rng.shuffle(cells)
        for slot, (n, b, l, f) in enumerate(cells, 1):
            yield r, slot, n, b, l, f, rows_per_batch // n


if __name__ == "__main__":
    for row in batches(sys.argv[1]):
        print(*row)
