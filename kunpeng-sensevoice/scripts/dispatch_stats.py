"""Paired queue-order test on the same 32 tasks, recomputable with no hardware."""

from argparse import ArgumentParser
from collections import defaultdict
import csv
from pathlib import Path
from random import Random
from statistics import median

from common import ROOT, RATE, SEED, normalize, read, selected, store
from score import items

WIDTHS = (4, 8, 16)
POLICIES = ("random", "longest")
ROUNDS = 7


def plan(records):
    ids = selected(records)
    rng = Random(SEED + 6)
    for turn in range(-1, ROUNDS):
        batch = ids * 2
        rng.shuffle(batch)
        longest = sorted(batch, key=lambda i: -records[i]["samples"])
        configs = [(n, name) for n in WIDTHS for name in POLICIES]
        rng.shuffle(configs)
        for n, name in configs:
            yield turn, n, name, (longest if name == "longest" else batch)


def summarize(folder, quality):
    records = sorted(items(quality), key=lambda v: v["id"])
    assert [v["id"] for v in records] == list(range(945))
    run = read(folder / "run.json")
    assert run["ids"] == selected(records) and len(run["cpus"]) == 16
    assert run["seed"] == SEED + 6 and run["rounds"] == ROUNDS
    assert len(run["startup"]) == sum(WIDTHS)
    raw = defaultdict(list)
    with (folder / "jobs.csv").open("r", encoding="utf-8", newline="") as f:
        for v in csv.DictReader(f):
            job = {k: (s if k in ("policy", "text") else int(s)) for k, s in v.items()}
            raw[job["round"], job["workers"], job["policy"]].append(job)
    results = {}
    for n in WIDTHS:
        ready = sorted([v for v in run["startup"] if v["workers"] == n], key=lambda v: v["rank"])
        assert [v["rank"] for v in ready] == list(range(n))
        assert all(len(v["cpus"]) == 16 // n and v["load_ns"] > 0 for v in ready)
        assert sum([v["cpus"] for v in ready], []) == run["cpus"]
        results[str(n)] = dict(
            workers=n, threads=16 // n, changed=0, policies={p: dict(batches=[]) for p in POLICIES}
        )
    for g, (r, n, p, batch) in zip(run["groups"], plan(records), strict=True):
        key = (r, n, p)
        assert (g["round"], g["workers"], g["policy"]) == key
        jobs = raw.pop(key)
        by_seq = sorted(jobs, key=lambda v: v["seq"])
        assert [v["seq"] for v in by_seq] == list(range(32))
        assert [v["id"] for v in by_seq] == batch
        assert {v["rank"] for v in jobs} == set(range(n))
        last = [0] * n
        changed = 0
        for v in jobs:
            assert last[v["rank"]] <= v["begin"] < v["end"] <= g["batch_ns"]
            last[v["rank"]] = v["end"]
            assert 0 < v["total_ns"] == v["pre_ns"] + v["ort_ns"] + v["ctc_ns"] <= v["end"] - v["begin"]
            assert min(v[k] for k in ("pre_ns", "ort_ns", "ctc_ns", "cpu_ns")) > 0
            ref = records[v["id"]]["predictions"]["int8"]
            assert v["frames"] == ref["frames"]
            changed += normalize(v["text"]) != normalize(ref["text"])
        if r < 0:
            continue
        audio = sum(records[i]["samples"] for i in batch) / RATE
        seconds = g["batch_ns"] / 1e9
        # Gap between the first worker to finish its entire share and the last one.
        results[str(n)]["policies"][p]["batches"].append(
            dict(
                round=r,
                audio_s=audio,
                seconds=seconds,
                throughput=audio / seconds,
                finish_gap_s=(max(last) - min(last)) / 1e9,
            )
        )
        results[str(n)]["changed"] += changed
    assert not raw
    for d in results.values():
        for obj in d["policies"].values():
            assert [x["round"] for x in obj["batches"]] == list(range(ROUNDS))
            for k in ("seconds", "throughput", "finish_gap_s"):
                obj[k] = median(v[k] for v in obj["batches"])
        a, b = [d["policies"][p]["batches"] for p in POLICIES]
        saving = [x["seconds"] - y["seconds"] for x, y in zip(a, b, strict=True)]
        d["saving_s"] = median(saving)
        d["wins"] = sum(v > 0 for v in saving)
    return results


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("folder", type=Path, nargs="?", default=ROOT / "measurements/dispatch")
    cli.add_argument("--quality", type=Path, default=ROOT / "measurements/quality")
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = summarize(args.folder, args.quality)
    if args.write:
        store(args.folder / "summary.json", result)
    else:
        assert result == read(args.folder / "summary.json")
    for n, d in result.items():
        print(
            n,
            d["changed"],
            d["wins"],
            round(d["saving_s"], 4),
            {
                p: {k: round(v, 4) for k, v in m.items() if k != "batches"}
                for p, m in d["policies"].items()
            },
        )
