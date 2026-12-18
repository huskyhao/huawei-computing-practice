"""Rebuild validation tensors without CANN, ONNX or private model files."""
import argparse
import hashlib
import json
import re

import numpy as np

from plan import BATCH, FEATURES, HIDDEN, INPUT_SEED, METHODS, OUTPUT, POOL, ROOT, WEIGHT_SEED


def references():
    # Draw the same int32 variates as the board, then widen before either product.
    weights = np.random.default_rng(WEIGHT_SEED)
    u = weights.integers(-2, 3, (FEATURES, HIDDEN), dtype=np.int32)
    v = weights.integers(-2, 3, (HIDDEN, OUTPUT), dtype=np.int32)
    x = np.random.default_rng(INPUT_SEED).integers(-2, 3, (POOL, BATCH, FEATURES), dtype=np.int32)
    h = np.maximum(x.astype(np.int64) @ u.astype(np.int64), 0)
    y = h @ v.astype(np.int64)
    arrays = {"x": x.astype("<i4"), "u": u.astype("<i4"), "v": v.astype("<i4")}
    # The target stores row-major, little-endian IEEE float32. Preserve signed zero.
    h32, y32 = h.astype("<f4"), y.astype("<f4")
    np.testing.assert_array_equal(h32, h)
    np.testing.assert_array_equal(y32, y)
    hashes = {}
    for mode in METHODS:
        arrays[mode] = y32
        hashes[mode] = {"final_sha256": hashlib.sha256(y32.tobytes()).hexdigest()}
        if mode != "merged":
            arrays[mode + "_h"] = h32
            hashes[mode]["intermediate_sha256"] = hashlib.sha256(h32.tobytes()).hexdigest()
    return arrays, hashes


def verify(label, arrays, hashes, require_npz):
    folder = ROOT / "measurements" / label
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    if (run["label"], run["pool"], run["input_seed"]) != (label, POOL, INPUT_SEED):
        raise ValueError(f"{label}: inconsistent label, pool size or input seed")
    if set(run["validation"]) != set(hashes):
        raise ValueError(f"{label}: unexpected validation method list")
    for method, expected in hashes.items():
        if run["validation"][method] != expected:
            raise ValueError(f"{label}: validation SHA-256 mismatch for {method}")

    archive = folder / "validation.npz"
    n_hashes = sum(map(len, hashes.values()))
    if not require_npz and not archive.exists():
        print(f"PASS {label}: {n_hashes} SHA-256 checks (no NPZ supplied)")
        return
    with np.load(archive, allow_pickle=False) as saved:
        if sorted(saved.files) != sorted(arrays):
            raise ValueError(f"{label}: unexpected array list in validation.npz")
        for name, expected in arrays.items():
            actual = saved[name]
            if actual.shape != expected.shape or actual.dtype != expected.dtype:
                raise ValueError(f"{label}: wrong shape or dtype for {name}")
            if actual.tobytes() != expected.tobytes():
                raise ValueError(f"{label}: byte mismatch for {name}")
    print(f"PASS {label}: {n_hashes} SHA-256 checks and {len(arrays)} exact NPZ arrays")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", nargs="+", default=["pilot", "formal", "control"])
    parser.add_argument("--require-npz", action="store_true", help="fail if any validation.npz is missing")
    args = parser.parse_args()
    if not all(re.fullmatch(r"[A-Za-z0-9_-]+", name) for name in args.labels):
        parser.error("Use simple measurement labels")
    build = ROOT / "measurements" / "build.json"
    if build.exists() and json.loads(build.read_text(encoding="utf-8"))["seed"] != WEIGHT_SEED:
        raise ValueError("build.json weight seed differs from plan.py")
    arrays, hashes = references()
    for label in args.labels:
        verify(label, arrays, hashes, args.require_npz)


if __name__ == "__main__":
    main()
