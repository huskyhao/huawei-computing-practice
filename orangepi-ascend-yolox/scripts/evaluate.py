"""Pairs CPU and NPU predictions on every image, kept separate from the latency experiment."""

import argparse
from contextlib import ExitStack
import csv
import os
from pathlib import Path
import random
import resource
from zipfile import ZipFile
import numpy as np

from check import compare
from detector import decode, prepare, post, COCO, NAMES
from engine import initialize, CPU, NPU
from fetch import ROOT, DATA, fetch
from plan import SEED, VARIANTS, store, data

FLOOR = 0.10


def evaluate(out, pilot):
    if not __debug__:
        raise RuntimeError("run without -O")
    fetch(DATA, offline=True)
    description = data()
    assert [c["id"] for c in description["categories"]] == COCO
    assert [c["name"].replace(" ", "_") for c in description["categories"]] == NAMES
    images = {row["id"]: row for row in description["images"]}
    order = sorted(images)
    rng = random.Random(SEED + 2)
    rng.shuffle(order)
    assert len(order) == 5000
    if pilot:
        order = order[:16]
    group = set(order)
    out.mkdir(parents=True, exist_ok=False)
    with (out / "truth.csv").open("x", newline="") as stream:
        gt = csv.writer(stream, lineterminator="\n")
        gt.writerow(["image", "category", "x", "y", "width", "height", "area", "crowd"])
        for a in description["annotations"]:
            if a["image_id"] in group:
                gt.writerow([a["image_id"], a["category_id"], *a["bbox"], a["area"], a["iscrowd"]])
    n_images = len(order)
    del description
    run = dict(
        images=n_images,
        seed=SEED + 2,
        floor=FLOOR,
        engines={},
        cpus=sorted(os.sched_getaffinity(0)),
        checked=0,
        detections={},
    )
    with ExitStack() as stack, ZipFile(ROOT / "models/val2017.zip") as z:
        run["device"] = initialize(stack)
        engines, writers = {}, {}

        def writer(name, header):
            f = stack.enter_context((out / (name + ".csv")).open("x", newline=""))
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header.split())
            return w

        check = writer(
            "pairs",
            "image width height model mae obj_mae class_mae max_abs cpu_gated npu_gated cpu_min cpu_max npu_min npu_max",
        )
        for mode in VARIANTS:
            for tag, engine in [("cpu3", CPU(mode, 3)), ("npu", NPU(stack, mode))]:
                key = mode + "_" + tag
                engines[key] = engine
                run["engines"][key] = engine.info
                run["detections"][key] = 0
                writers[key] = writer(key, "image category score x1 y1 x2 y2")
        for pos, i in enumerate(order):
            row = images[i]
            b = z.read("val2017/" + row["file_name"])
            frame = decode(b)
            x, geom = prepare(frame)
            assert geom[1:] == (row["width"], row["height"])
            variants = list(VARIANTS)
            rng.shuffle(variants)
            for mode in variants:
                ys, candidates = {}, {}
                backends = ["cpu3", "npu"]
                rng.shuffle(backends)
                for tag in backends:
                    key = mode + "_" + tag
                    y, _, _ = engines[key].infer(x)
                    boxes = post(y, geom, threshold=FLOOR)
                    assert boxes == post(y, geom, threshold=FLOOR, gated=False)
                    active = post(y, geom)
                    assert active == post(y, geom, gated=False)
                    assert active == [box for box in boxes if box[1] >= float(np.float32(0.30))]
                    run["checked"] += 1
                    candidates[tag] = int(np.count_nonzero(y[0, :, 4] >= 0.30 - 2e-6))
                    ys[tag] = y
                    run["detections"][key] += len(boxes)
                    writers[key].writerows([i, *det] for det in boxes)
                diff = compare(ys["cpu3"], ys["npu"])
                check.writerow(
                    [
                        i,
                        *geom[1:],
                        mode,
                        diff["mae"],
                        diff["obj_mae"],
                        diff["class_mae"],
                        diff["max_abs"],
                        candidates["cpu3"],
                        candidates["npu"],
                        diff["cpu_min"],
                        diff["cpu_max"],
                        diff["npu_min"],
                        diff["npu_max"],
                    ]
                )
            if (pos + 1) % 100 == 0:
                print(pos + 1, n_images, run["detections"], os.getloadavg(), flush=True)
    run["max_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    assert min(run["detections"].values()) > 0
    store(out / "run.json", run)
    print(run, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("--pilot", action="store_true")
    args = cli.parse_args()
    evaluate(args.out, args.pilot)
