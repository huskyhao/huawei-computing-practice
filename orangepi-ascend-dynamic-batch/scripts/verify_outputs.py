"""Re-evaluate the saved board outputs independently with NumPy int64."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from plan import cases, POOL, SEED

ROOT = Path(__file__).resolve().parents[1]


def verify(label):
    folder = ROOT / 'measurements' / label
    meta = json.loads((folder / 'run.json').read_text())
    build = json.loads((folder.parent / 'build.json').read_text())
    with np.load(folder / 'reference.npz', allow_pickle=False) as f:
        rng = np.random.default_rng(build['seed'])
        u, v = [rng.integers(-2, 3, shape, dtype=np.int32).astype(np.int64)
                for shape in ((256, 512), (512, 128))]
        x = np.random.default_rng(SEED).integers(-2, 3, (POOL, 128, 256), dtype=np.int32)
        for key, array in [('u', u), ('v', v), ('x', x)]:
            np.testing.assert_array_equal(f[key], array)
        hidden = np.dot(x.astype(np.int64), u)
        hidden[hidden < 0] = 0
        ref = np.dot(hidden, v)
        np.testing.assert_array_equal(f['cpu'], ref)
        count = 0
        for (n, policy), _ in cases():
            key = f'{policy}_{n}'
            actual = f[key]
            expected = ref[:, :n].astype('<f4')
            np.testing.assert_array_equal(actual, expected)
            assert actual.dtype == expected.dtype and actual.tobytes() == expected.tobytes()
            assert hashlib.sha256(actual.tobytes()).hexdigest() == meta['checked'][key]
            count += actual.size
    print('PASS:', label, count, 'float32 outputs from pre-validation exactly match int64 reference')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--label', default='formal')
    args = p.parse_args()
    if not __debug__ or not args.label.replace('-', '').replace('_', '').isalnum():
        raise ValueError('Enable assertions and choose an output label')
    verify(args.label)
