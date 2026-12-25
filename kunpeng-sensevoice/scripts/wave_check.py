"""Control for quantizing the waveform independently of quantizing the ASR graph."""

from argparse import ArgumentParser
import json
from pathlib import Path
from random import Random

import numpy as np

from asr import Recognizer, read_wave
from common import MODELS, ROOT, SEED, digest, store


def compare():
    paths = {"float": ROOT / "samples/heritage-f32.wav", "pcm16": ROOT / "assets/heritage.wav"}
    signals = {k: read_wave(p) for k, p in paths.items()}
    x, y = signals.values()
    assert x.shape == y.shape == (115200,)
    assert np.array_equal(y, np.clip(np.rint(x * 32768), -32768, 32767) / 32768)
    error = np.abs(x - y)
    report = dict(
        samples=len(x),
        max_abs=float(error.max()),
        mean_abs=float(error.mean(dtype=np.float64)),
        changed=int(np.sum(error > 0)),
        sha256={k: digest(p) for k, p in paths.items()},
        threads=8,
        models={},
    )
    rng = Random(SEED + 7)
    for model in MODELS:
        engine = Recognizer(model, 8)
        first = {}
        records = []
        for r in range(3):
            names = list(paths)
            rng.shuffle(names)
            for key in names:
                feeds = engine.features(signals[key])
                (matrix,) = engine.session.run(["logits"], feeds)
                assert np.isfinite(matrix).all()
                if key not in first:
                    first[key] = matrix
                text, ids = engine.decode(matrix)
                records.append(dict(round=r, signal=key, text=text, ids=ids))
                assert engine.decode(first[key]) == (text, ids)
        a, b = (first[k][0] for k in ("float", "pcm16"))
        ia, ib = a.argmax(-1), b.argmax(-1)
        changes = []
        for t in np.flatnonzero(ia != ib):
            i, j = int(ia[t]), int(ib[t])
            changes.append(
                dict(
                    frame=int(t),
                    float_id=i,
                    pcm16_id=j,
                    float_token=engine.vocab[i],
                    pcm16_token=engine.vocab[j],
                    float_gap=float(a[t, i] - a[t, j]),
                    pcm16_gap=float(b[t, j] - b[t, i]),
                )
            )
        report["models"][model] = dict(records=records, argmax_changes=changes)
        del engine
    return report


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    data = compare()
    if args.out:
        store(args.out, data)
    for key, d in data["models"].items():
        print(key, {r["signal"]: r["text"] for r in d["records"]})
        print(json.dumps(d["argmax_changes"], ensure_ascii=False))
