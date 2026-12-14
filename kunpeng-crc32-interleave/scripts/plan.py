"""Deterministic randomized measurement plan; one row per timed batch."""
from itertools import product
from random import Random
from sys import argv

METHODS = ("byte_table", "hw_byte", "hw_word", "serial4", "interleave4")
LENGTHS = (64, 1500, 4096, 65536)
SEED = 314159


def batches(mode):
    rounds, mib = {"pilot": (1, 1), "formal": (11, 32)}[mode]
    rng = Random(SEED)
    for r in range(1, rounds + 1):
        cells = list(product(LENGTHS, range(len(METHODS))))
        rng.shuffle(cells)
        for slot, (length, index) in enumerate(cells, 1):
            yield r, slot, length, index, (mib << 20) // (4 * length)


if __name__ == "__main__":
    for row in batches(argv[1]):
        print(*row)
