"""A known transcript, then paired inference over the entire Mandarin test split."""

import argparse
import os
from pathlib import Path
import resource
import json
import random
import numpy as np
from asr import Recognizer, read_wave, lfr, collapse
from common import ROOT, SEED, MODELS, read, store, normalize, distance, digest


def evaluate(out, pilot):
    assert __debug__
    info = read(ROOT / "models/index.json")
    out.mkdir(parents=True, exist_ok=False)
    assert collapse([0, 7, 7, 0, 7, 8, 8, 0]) == [7, 7, 8]
    assert lfr(np.arange(8)[:, None], 7, 6).tolist() == [[[0, 0, 0, 0, 1, 2, 3], [3, 4, 5, 6, 7, 7, 7]]]
    assert distance("测试", "测试") == 0 and distance("一二三", "二四") == 2
    assert normalize("Ａ！说，１。") == "a说1"
    example = next(i for i in info if i["file"] == "10026684690566417990.wav")
    assert normalize(example["ref"]) == "这并不是告别这是一个篇章的结束也是新篇章的开始"
    nthreads = 2 if pilot else 8
    asrs = {k: Recognizer(k, nthreads) for k in MODELS}
    test_wave = read_wave(ROOT / "models/test" / example["file"])
    for engine in asrs.values():
        inputs = engine.features(test_wave)
        (y,) = engine.session.run(["logits"], inputs)
        assert np.isfinite(y).all() and y.shape[-1] == 25055
        text, ids = engine.decode(y)
        assert distance(normalize(example["ref"]), normalize(text)) <= 1
        print(text, "FBank + LFR", inputs["x"].shape, "logits", y.shape)
    ids = list(range(len(info)))
    random.Random(SEED).shuffle(ids)
    if pilot:
        ids = [example["id"]] + [i for i in ids if i != example["id"]][:7]
    counts = {k: 0 for k in MODELS}
    chars = 0
    rng = random.Random(SEED + 1)
    with (out / "transcripts.jsonl").open("x", encoding="utf-8", newline="\n") as out_file:
        for pos, i in enumerate(ids):
            record = info[i]
            path = ROOT / "models/test" / record["file"]
            assert digest(path) == record["sha256"]
            wave = read_wave(path)
            assert len(wave) == record["samples"]
            ref = normalize(record["ref"])
            chars += len(ref)
            names = list(asrs)
            rng.shuffle(names)
            sample = dict(record, predictions={})
            for name in names:
                result = asrs[name].run(wave)
                result["edits"] = distance(ref, normalize(result["text"]))
                counts[name] += result["edits"]
                sample["predictions"][name] = result
            out_file.write(json.dumps(sample, ensure_ascii=False, separators=(",", ":")) + "\n")
            if pilot or (pos + 1) % 50 == 0:
                print(pos + 1, len(ids), counts, chars, os.getloadavg(), flush=True)
                out_file.flush()
    assert all(n / chars < 0.4 for n in counts.values()), counts
    run = dict(
        threads=nthreads,
        cpus=sorted(os.sched_getaffinity(0)),
        n=len(ids),
        ref_chars=chars,
        edits=counts,
        loads_ns={k: v.load_ns for k, v in asrs.items()},
        total_samples=sum(info[i]["samples"] for i in ids),
        max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    store(out / "run.json", run)
    print(run)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("--pilot", action="store_true")
    args = cli.parse_args()
    evaluate(args.out, args.pilot)
