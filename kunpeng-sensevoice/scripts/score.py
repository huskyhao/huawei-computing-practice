"""Standard-library recheck of the recognition corpus and sentence-cluster bootstrap."""

from collections import defaultdict
import argparse
import json
import math
from pathlib import Path
import random
from common import MODELS, RATE, ROOT, SEED, distance, normalize, group, store, read


def items(folder):
    with (folder / "transcripts.jsonl").open(encoding="utf-8") as f:
        return [json.loads(s) for s in f]


def bootstrap(rows, repetitions=2000):
    # Sample sentence IDs, carrying ALL recordings and BOTH systems along each time.
    clusters = defaultdict(lambda: [0, 0])
    for r in rows:
        a = r["predictions"]
        v = clusters[r["sentence"]]
        v[0] += len(normalize(r["ref"]))
        v[1] += a["int8"]["edits"] - a["fp32"]["edits"]
    values = [clusters[k] for k in sorted(clusters)]
    rng = random.Random(SEED + 4)
    estimates = []
    for _ in range(repetitions):
        count = diff = 0
        for _ in values:
            length, delta = values[rng.randrange(len(values))]
            count += length
            diff += delta
        estimates.append(100 * diff / count)
    estimates.sort()
    return dict(
        clusters=len(values),
        repetitions=repetitions,
        seed=SEED + 4,
        low=estimates[math.ceil(repetitions * 0.025) - 1],
        high=estimates[math.ceil(repetitions * 0.975) - 1],
    )


def summarize(folder, full=False):
    rows = items(folder)
    run = read(folder / "run.json")
    assert run["n"] == len(rows) and len({r["file"] for r in rows}) == len(rows)
    ids = list(range(945))
    random.Random(SEED).shuffle(ids)
    if len(rows) == 8:
        ids = [369] + [i for i in ids if i != 369][:7]
    assert [r["id"] for r in rows] == ids
    assert sum(r["samples"] for r in rows) == run["total_samples"]
    assert set(run["loads_ns"]) == set(MODELS)
    rng = random.Random(SEED + 1)
    if full:
        index = read(ROOT / "models/index.json")
        tokens = {
            int(k): t
            for t, k in (
                s.rsplit(" ", 1)
                for s in (ROOT / "models/tokens.txt").read_text(encoding="utf-8").splitlines()
            )
        }
    for r in rows:
        ref = normalize(r["ref"])
        names = list(MODELS)
        rng.shuffle(names)
        assert list(r["predictions"]) == names
        fb = 1 + (r["samples"] - 400) // 160
        if full:
            assert {k: v for k, v in r.items() if k != "predictions"} == index[r["id"]]
        for m in names:
            p = r["predictions"][m]
            assert p["edits"] == distance(ref, normalize(p["text"]))
            assert p["frames"] == (fb + 5) // 6
            assert all(0 < v < 25055 for v in p["ids"])
            assert p["total_ns"] == p["pre_ns"] + p["ort_ns"] + p["ctc_ns"]
            assert min(p[k] for k in ("pre_ns", "ort_ns", "ctc_ns", "cpu_ns")) > 0
            if full:
                import re

                decoded = "".join(tokens[v] for v in p["ids"]).replace("▁", " ")
                assert p["text"] == re.sub(r"<\|[^|]*\|>", "", decoded).strip()
    result = {}
    for name in ("all", "han", "mixed"):
        subset = [r for r in rows if name == "all" or group(normalize(r["ref"])) == name]
        if not subset:
            continue
        chars = sum(len(normalize(s["ref"])) for s in subset)
        stat = dict(count=len(subset), chars=chars, seconds=sum(s["samples"] for s in subset) / RATE)
        for model in MODELS:
            errs = [s["predictions"][model]["edits"] for s in subset]
            stat[model] = dict(edits=sum(errs), cer=100 * sum(errs) / chars, exact=errs.count(0))
        pairs = [s["predictions"] for s in subset]
        delta = [p["int8"]["edits"] - p["fp32"]["edits"] for p in pairs]
        stat.update(
            improved=sum(v < 0 for v in delta),
            worse=sum(v > 0 for v in delta),
            tied=delta.count(0),
            delta_pp=100 * sum(delta) / chars,
            identical=sum(normalize(p["fp32"]["text"]) == normalize(p["int8"]["text"]) for p in pairs),
        )
        result[name] = stat
    assert result["all"]["chars"] == run["ref_chars"]
    assert all(run["edits"][m] == result["all"][m]["edits"] for m in MODELS)
    if len(rows) == 945:
        result["bootstrap"] = bootstrap(rows)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("folder", type=Path, nargs="?", default=ROOT / "measurements/quality")
    cli.add_argument(
        "--full", action="store_true", help="also verify against local vocab and corpus index"
    )
    cli.add_argument("--write", action="store_true")
    opt = cli.parse_args()
    result = summarize(opt.folder, opt.full)
    out = opt.folder / "summary.json"
    if opt.write:
        store(out, result)
    else:
        assert result == read(out)
    print(json.dumps(result, ensure_ascii=False, indent=2))
