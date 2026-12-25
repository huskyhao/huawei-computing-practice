"""Verify the job schedule and worker placement; calculate throughput from complete batches."""

import argparse
from collections import defaultdict
import csv
from math import ceil
from pathlib import Path
import random
from statistics import median

from common import RATE, ROOT, SEED, normalize, read, selected, store
from score import items

GROUPS = (1, 2, 4, 8)


def plan(ids, rounds):
    rng = random.Random(SEED + 5)
    for r in range(-1, rounds):
        order = list(GROUPS)
        rng.shuffle(order)
        batch = ids * 2
        rng.shuffle(batch)
        for n in order:
            yield r, n, batch


def summarize(folder, quality):
    records = sorted(items(quality), key=lambda r: r["id"])
    ids = selected(records)
    run = read(folder / "run.json")
    assert ids == run["sample_ids"] and len(run["cpus"]) == 16
    for n in GROUPS:
        ready = sorted((v for v in run["startup"] if v["workers"] == n), key=lambda v: v["rank"])
        assert [v["rank"] for v in ready] == list(range(n))
        assert all(len(v["cpus"]) == 16 // n and v["load_ns"] > 0 for v in ready)
        assert sum([v["cpus"] for v in ready], []) == run["cpus"]
    raw = defaultdict(list)
    with (folder / "jobs.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            d = {k: (int(v) if k != "text" else v) for k, v in r.items()}
            raw[d["round"], d["workers"]].append(d)
    results = {n: dict(samples=[], completion_ns=[], service_ns=[], mismatches=0) for n in GROUPS}
    schedule = plan(ids, run["rounds"])
    for group, (rnd, n, batch) in zip(run["groups"], schedule, strict=True):
        assert (group["round"], group["workers"]) == (rnd, n)
        data = raw.pop((rnd, n))
        ordered = sorted(data, key=lambda v: v["seq"])
        assert [v["seq"] for v in ordered] == list(range(len(batch)))
        assert [v["id"] for v in ordered] == batch
        assert set(v["rank"] for v in data) == set(range(n))
        ends = [0] * n
        total_cpu = 0
        for row in data:
            assert ends[row["rank"]] <= row["begin"] < row["end"] <= group["batch_ns"]
            assert row["total_ns"] == sum(row[k + "_ns"] for k in ("pre", "ort", "ctc"))
            assert 0 < row["total_ns"] <= row["end"] - row["begin"]
            ends[row["rank"]] = row["end"]
            gold = records[row["id"]]["predictions"]["int8"]
            assert row["frames"] == gold["frames"]
            total_cpu += row["cpu_ns"]
            if rnd >= 0:
                results[n]["completion_ns"].append(row["end"])
                results[n]["service_ns"].append(row["total_ns"])
                results[n]["mismatches"] += int(normalize(gold["text"]) != normalize(row["text"]))
        if rnd >= 0:
            audio = sum(records[i]["samples"] for i in batch) / RATE
            results[n]["samples"].append(
                dict(
                    audio_s=audio,
                    elapsed_s=group["batch_ns"] / 1e9,
                    throughput=audio * 1e9 / group["batch_ns"],
                    cpu_rtf=total_cpu / 1e9 / audio,
                )
            )
    assert not raw
    final = {}
    for n, v in results.items():
        throughputs = [x["throughput"] for x in v["samples"]]
        ends = sorted(v["completion_ns"])
        final[str(n)] = dict(
            workers=n,
            threads=16 // n,
            jobs=len(ends),
            batches=v["samples"],
            throughput=median(throughputs),
            lo=min(throughputs),
            hi=max(throughputs),
            batch_s=median(x["elapsed_s"] for x in v["samples"]),
            cpu_rtf=median(x["cpu_rtf"] for x in v["samples"]),
            p95_completion_s=ends[ceil(0.95 * len(ends)) - 1] / 1e9,
            p50_service_ms=median(v["service_ns"]) / 1e6,
            changed=v["mismatches"],
        )
    return final


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("folder", type=Path, nargs="?", default=ROOT / "measurements/workers")
    cli.add_argument("--quality", type=Path, default=ROOT / "measurements/quality")
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    summary = summarize(args.folder, args.quality)
    if args.write:
        store(args.folder / "summary.json", summary)
    else:
        assert read(args.folder / "summary.json") == summary
    for n, r in summary.items():
        print(n, {k: round(v, 5) for k, v in r.items() if k != "batches"})
