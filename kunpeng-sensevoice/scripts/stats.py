"""Recompute per-request and isolated launch statistics. No numerical packages required."""

from argparse import ArgumentParser
import csv
from math import ceil
from pathlib import Path
import random
from statistics import median, mean
from common import MODELS, CONFIGS, RATE, ROOT, SEED, order, read, store, selected, normalize
from score import items

STAGES = ["pre", "ort", "ctc"]


def read_requests(folder):
    with (folder / "requests.csv").open(encoding="utf-8", newline="") as f:
        return [
            {
                key: (v if key in ("text", "model") else float(v) if key == "load1" else int(v))
                for key, v in row.items()
            }
            for row in csv.DictReader(f)
        ]


def aggregate(rows):
    total = sum(r["total_ns"] for r in rows)
    samples = sum(r["samples"] for r in rows)
    cpu = sum(r["cpu_ns"] for r in rows)
    times = sorted(r["total_ns"] for r in rows)
    return dict(
        n=len(rows),
        audio_s=samples / RATE,
        p50_ms=median(times) / 1e6,
        p95_ms=times[ceil(0.95 * len(times)) - 1] / 1e6,
        mean_ms=mean(times) / 1e6,
        rtf=total / 1e9 / (samples / RATE),
        cpu_rtf=cpu / 1e9 / (samples / RATE),
        active_cores=cpu / total,
        audio_per_s=(samples / RATE) / (total / 1e9),
        **{k + "_ms": mean(r[k + "_ns"] for r in rows) / 1e6 for k in STAGES},
    )


def summarize(folder, quality):
    raw = read_requests(folder)
    run = read(folder / "run.json")
    assert run["seed"] == SEED
    records = sorted(items(quality), key=lambda r: r["id"])
    ids = selected(records, len(run["sample_ids"]))
    assert len(records) == 945 and ids == run["sample_ids"]
    assert run["nrows"] == len(raw)
    conf = CONFIGS.copy()
    random.Random(SEED + 2).shuffle(conf)
    assert [(r["model"], r["threads"]) for r in run["loads"]] == conf
    assert all(r["load_ns"] >= r["session_ns"] > 0 for r in run["loads"])
    schedule = order(ids, run["rounds"], run["warmups"])
    for r, step in zip(raw, schedule, strict=True):
        assert (r["round"], r["id"], r["model"], r["threads"]) == step
        assert r["total_ns"] == sum(r[k + "_ns"] for k in STAGES)
        assert all(r[k + "_ns"] > 0 for k in [*STAGES, "cpu"])
        gold = records[r["id"]]
        assert (
            r["samples"] == gold["samples"] and r["frames"] == gold["predictions"][r["model"]]["frames"]
        )
    rows = [r for r in raw if r["round"] >= 0]
    result = dict(
        active=len(rows),
        preheat=len(raw) - len(rows),
        configs={},
        load_min=min(r["load1"] for r in rows),
        load_max=max(r["load1"] for r in rows),
    )
    for model, threads in CONFIGS:
        group = [r for r in rows if (r["model"], r["threads"]) == (model, threads)]
        times = [aggregate([v for v in group if v["round"] == i])["rtf"] for i in range(run["rounds"])]
        differences = sum(
            normalize(r["text"]) != normalize(records[r["id"]]["predictions"][model]["text"])
            for r in group
        )
        result["configs"][f"{model}_{threads}"] = dict(
            **aggregate(group),
            changed=differences,
            round_rtf=times,
            min_rtf=min(times),
            max_rtf=max(times),
        )
    return result


def launch(path):
    run = read(path)
    init = run["rows"]
    seed = random.Random(SEED + 3)
    assert len(init) == 10
    for i in range(5):
        names = list(MODELS)
        seed.shuffle(names)
        assert [(v["round"], v["model"]) for v in init[i * 2 : i * 2 + 2]] == [(i, m) for m in names]
    summary = {}
    for m in MODELS:
        rows = [row for row in init if row["model"] == m]
        assert all(
            r["threads"] == 8
            and r["max_rss_kib"] >= r["loaded_kib"] >= r["before_kib"] > 0
            and r["load_ns"] >= r["session_ns"] > 0
            and r["first_ns"] > 0
            for r in rows
        )
        summary[m] = dict(
            load_ms=median(r["load_ns"] for r in rows) / 1e6,
            first_ms=median(r["first_ns"] for r in rows) / 1e6,
            peak_mib=median(r["max_rss_kib"] for r in rows) / 1024,
        )
    return summary


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("folder", nargs="?", type=Path, default=ROOT / "measurements/formal")
    cli.add_argument("--quality", type=Path, default=ROOT / "measurements/quality")
    cli.add_argument("--write", action="store_true")
    opt = cli.parse_args()
    s = summarize(opt.folder, opt.quality)
    path = opt.folder / "summary.json"
    if opt.write:
        store(path, s)
    else:
        assert s == read(path)
    for key, val in s["configs"].items():
        print(
            key,
            "P50/P95 (ms), RTF, CPU s/audio s, changed",
            *(round(val[k], 5) for k in ("p50_ms", "p95_ms", "rtf", "cpu_rtf", "changed")),
        )
    if (opt.folder.parent / "load.json").exists():
        print(launch(opt.folder.parent / "load.json"))
