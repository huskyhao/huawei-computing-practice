"""Verify trial order, output hashes, timing sums and regenerated summary."""

from argparse import ArgumentParser
from collections import defaultdict
import math
from pathlib import Path
from statistics import mean, median

from fetch import ROOT
from plan import CONFIGS, VARIANTS, STAGES, SEED, ids_for_bench, order, read, store, fingerprint
from quality import rows, boxes, f32


def requests(folder):
    return [
        {
            k: v if k in ("model", "route", "digest") else float(v) if k == "load1" else int(v)
            for k, v in r.items()
        }
        for r in rows(folder / "requests.csv")
    ]


def output_ids(quality, ids):
    dims = {int(r["image"]): (int(r["width"]), int(r["height"])) for r in rows(quality / "pairs.csv")}
    result = {}
    for m in VARIANTS:
        for route in ("cpu3", "npu"):
            pred = boxes(quality / (m + "_" + route + ".csv"), dims)
            for i in ids:
                targets = [[c, s, *b] for c, s, b in pred[i] if s >= f32(0.30)]
                result[i, m, route] = len(targets), fingerprint(targets)
    return result


def aggregate(records):
    times = sorted(r["total_ns"] for r in records)
    stages = {k: mean(r[k + "_ns"] for r in records) / 1e6 for k in STAGES}
    return dict(
        n=len(times),
        mean_ms=mean(times) / 1e6,
        p50_ms=median(times) / 1e6,
        p95_ms=times[math.ceil(0.95 * len(times)) - 1] / 1e6,
        infer_p50_ms=median(r["infer_ns"] for r in records) / 1e6,
        post_p50_ms=median(r["post_ns"] for r in records) / 1e6,
        copy_ms=stages["feed"] + stages["read"],
        serial_fps=1e9 / mean(times),
        stages_ms=stages,
    )


def summarize(folder, quality):
    run = read(folder / "run.json")
    data = requests(folder)
    assert run["seed"] == SEED and run["rows"] == len(data)
    assert run["device"]["soc"] == "Ascend310B1" and run["device"]["run_mode"] == 0
    ids = ids_for_bench({int(r["image"]) for r in rows(quality / "pairs.csv")}, len(run["images"]))
    assert ids == run["images"]
    expected = output_ids(quality, ids)
    grouped = defaultdict(list)
    seen = {}
    for r, planned in zip(data, order(ids, run["rounds"], run["warmups"]), strict=True):
        assert (r["round"], r["image"], r["model"], r["route"]) == planned
        assert all(r[k + "_ns"] > 0 for k in STAGES)
        assert r["total_ns"] == sum(r[k + "_ns"] for k in STAGES)
        route = "npu" if r["route"] == "npu_dense" else r["route"]
        key = r["image"], r["model"], route
        signature = r["boxes"], r["digest"]
        assert seen.setdefault(key, signature) == signature
        if route != "cpu1":
            assert signature == expected[key], (key, signature, expected[key])
        if r["round"] >= 0:
            grouped[r["model"], r["route"]].append(r)
    summary = dict(
        active=sum(map(len, grouped.values())),
        preheat=len(data) - sum(map(len, grouped.values())),
        images=len(ids),
        configs={},
        comparisons={},
    )
    for key in CONFIGS:
        batch = grouped[key]
        agg = aggregate(batch)
        medians = [
            median(r["total_ns"] for r in batch if r["round"] == j) / 1e6 for j in range(run["rounds"])
        ]
        summary["configs"]["_".join(key)] = dict(**agg, round_p50=medians)
    for model in VARIANTS:

        def get(route):
            return summary["configs"][model + "_" + route]

        def keyed(route):
            return {(r["round"], r["image"]): r for r in grouped[model, route]}

        fast, dense = keyed("npu"), keyed("npu_dense")
        summary["comparisons"][model] = dict(
            speedup_cpu1=get("cpu1")["p50_ms"] / get("npu")["p50_ms"],
            speedup_cpu3=get("cpu3")["p50_ms"] / get("npu")["p50_ms"],
            call_speedup=get("cpu3")["infer_p50_ms"] / get("npu")["infer_p50_ms"],
            post_speedup=get("npu_dense")["post_p50_ms"] / get("npu")["post_p50_ms"],
            paired_post_saving_ms=median(dense[k]["post_ns"] - r["post_ns"] for k, r in fast.items())
            / 1e6,
            paired_total_saving_ms=median(dense[k]["total_ns"] - r["total_ns"] for k, r in fast.items())
            / 1e6,
            post_wins=sum(dense[k]["post_ns"] > r["post_ns"] for k, r in fast.items()),
            total_wins=sum(dense[k]["total_ns"] > r["total_ns"] for k, r in fast.items()),
        )
    return summary


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("folder", type=Path, nargs="?", default=ROOT / "measurements/formal")
    cli.add_argument("--quality", type=Path, default=ROOT / "measurements/quality")
    cli.add_argument("--write", action="store_true")
    opt = cli.parse_args()
    s = summarize(opt.folder, opt.quality)
    if opt.write:
        store(opt.folder / "summary.json", s)
    else:
        assert s == read(opt.folder / "summary.json")
    for key, stat in s["configs"].items():
        print(
            key,
            *(
                round(stat[k], 4)
                for k in ["infer_p50_ms", "post_p50_ms", "p50_ms", "p95_ms", "serial_fps"]
            ),
        )
    print(s["comparisons"])
