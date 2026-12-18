"""Common dimensions and reproducible, interleaved sampling order."""
import hashlib
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]
BATCH, FEATURES, HIDDEN, OUTPUT = 64, 128, 1024, 64
X_BYTES, H_BYTES, Y_BYTES = (BATCH*n*4 for n in (FEATURES, HIDDEN, OUTPUT))
METHODS = ('python_bytes', 'd2d', 'shared', 'merged')
MODEL_DIMS = {'front': (FEATURES, HIDDEN), 'back': (HIDDEN, OUTPUT), 'full': (FEATURES, OUTPUT)}
WEIGHT_SEED, INPUT_SEED, ORDER_SEED = 31010, 31011, 31012
POOL = 12
FIELDS = ('round', 'repeat', 'slot', 'input', 'method', 'input_ns', 'front_ns',
          'handoff_ns', 'back_ns', 'full_ns', 'read_ns', 'total_ns')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def schedule(rounds, repeats):
    rng = random.Random(ORDER_SEED)
    order = list(METHODS)
    for rd in range(rounds):
        for i in range(repeats):
            rng.shuffle(order)
            # One input per complete block, same input for all four paths.
            for slot, method in enumerate(order):
                yield rd, i, slot, (rd*repeats+i) % POOL, method
