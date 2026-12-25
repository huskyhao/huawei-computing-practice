"""Preloaded JPEG bytes to detection lists, batch one. One active request at a time."""

from argparse import ArgumentParser
from contextlib import ExitStack
import csv
import os
from pathlib import Path
import resource
from zipfile import ZipFile

from detector import request
from engine import initialize, CPU, NPU
from fetch import ROOT
from plan import VARIANTS, SEED, data, ids_for_bench, fingerprint, order, store, STAGES


def benchmark(out, pilot):
    if not __debug__:
        raise RuntimeError("run without -O")
    images = {im["id"]: im["file_name"] for im in data()["images"]}
    ids = ids_for_bench(images, 4 if pilot else 48)
    with ZipFile(ROOT / "models/val2017.zip") as z:
        batch = {i: z.read("val2017/" + images[i]) for i in ids}
    rounds, warmups = (1, 2) if pilot else (9, 10)
    out.mkdir(parents=True, exist_ok=False)
    run = dict(
        seed=SEED,
        cpus=sorted(os.sched_getaffinity(0)),
        images=ids,
        rounds=rounds,
        warmups=warmups,
        engines={},
        counts={},
    )
    print("Start", {k: run[k] for k in ("cpus", "rounds", "warmups")}, os.getloadavg(), flush=True)
    fields = [
        "round",
        "image",
        "model",
        "route",
        "boxes",
        "digest",
        *[k + "_ns" for k in STAGES],
        "total_ns",
        "load1",
    ]
    n = 0
    seen = {}
    with ExitStack() as stack, (out / "requests.csv").open("x", newline="") as f:
        run["device"] = initialize(stack)
        engines = {}
        for model in VARIANTS:
            for label, engine in (
                ("cpu1", CPU(model, 1)),
                ("cpu3", CPU(model, 3)),
                ("npu", NPU(stack, model)),
            ):
                engines[model, label] = engine
                run["engines"][model + "_" + label] = engine.info
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for r, image, model, label in order(ids, rounds, warmups):
            route = "npu" if label.startswith("npu") else label
            engine = engines[model, route]
            load = os.getloadavg()[0]
            det, times, y, _ = request(engine, batch[image], gated=label != "npu_dense")
            stamp = fingerprint(det)
            key = image, model, route
            assert seen.setdefault(key, stamp) == stamp, key
            del y
            writer.writerow(
                dict(
                    round=r,
                    image=image,
                    model=model,
                    route=label,
                    boxes=len(det),
                    digest=stamp,
                    load1=load,
                    **times,
                )
            )
            n += 1
            if n % 128 == 0:
                f.flush()
                print("done", n, os.getloadavg(), flush=True)
        run["rows"] = n
        run["max_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    store(out / "run.json", run)
    print(n, "requests including warmups, deterministic outputs", flush=True)


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("--pilot", action="store_true")
    args = cli.parse_args()
    benchmark(args.out, args.pilot)
