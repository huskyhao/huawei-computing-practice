"""Recompute fixed-threshold micro precision/recall from boxes. No ML runtime needed."""

import argparse
from collections import defaultdict, Counter
import csv
import math
from pathlib import Path
import statistics
import struct
from plan import VARIANTS, read, store

KEYS = [m + "_" + b for m in VARIANTS for b in ("cpu3", "npu")]


def rows(file):
    with file.open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def area(b):
    return (b[2] - b[0]) * (b[3] - b[1])


def overlap(a, b, crowd=False):
    width = min(a[2], b[2]) - max(a[0], b[0])
    height = min(a[3], b[3]) - max(a[1], b[1])
    if width <= 0 or height <= 0:
        return 0.0
    common = width * height
    return common / (area(a) if crowd else area(a) + area(b) - common)


def partition(pixels):
    return "small" if pixels < 32**2 else ("medium" if pixels < 96**2 else "large")


def truth(path):
    refs = defaultdict(list)
    for row in rows(path):
        x, y, w, h = [float(row[k]) for k in ("x", "y", "width", "height")]
        category, crowd = int(row["category"]), int(row["crowd"])
        assert crowd in (0, 1) and w > 0 and h > 0
        refs[int(row["image"])].append(
            (category, (x, y, x + w, y + h), crowd, partition(float(row["area"])))
        )
    return refs


def boxes(path, dims):
    out = defaultdict(list)
    for r in rows(path):
        i = int(r["image"])
        w, h = dims[i]
        score = float(r["score"])
        box = tuple(float(r[k]) for k in ("x1", "y1", "x2", "y2"))
        assert 0 <= box[0] < box[2] <= w and 0 <= box[1] < box[3] <= h
        assert f32(0.10) <= score <= 1.000002
        assert not out[i] or out[i][-1][1] >= score
        out[i].append((int(r["category"]), score, box))
    return out


def match(refs, preds, conf, threshold):
    # For each image and category, match descending scores to unused regular GT first.
    counts = Counter()
    reference, matched = Counter(), Counter()
    for i in set(refs) | set(preds):
        gt = refs.get(i, ())
        used = set()
        for _, _, crowd, size in gt:
            if not crowd:
                reference[size] += 1
        for cat, score, box in preds.get(i, ()):
            if score < f32(conf):
                break
            best, index = threshold, None
            ignore = False
            for j, (label, target, crowd, size) in enumerate(gt):
                if label != cat or j in used:
                    continue
                ratio = overlap(box, target, crowd)
                if crowd:
                    ignore |= ratio >= threshold
                elif ratio >= best:
                    best, index = ratio, j
            if index is not None:
                used.add(index)
                matched[gt[index][-1]] += 1
                counts["tp"] += 1
            elif ignore:
                counts["ignored"] += 1
            else:
                counts["fp"] += 1
    tp, fp = counts["tp"], counts["fp"]
    n = sum(reference.values())
    return dict(
        tp=tp,
        fp=fp,
        fn=n - tp,
        ignored=counts["ignored"],
        gt=n,
        precision=tp / max(1, tp + fp),
        recall=tp / max(1, n),
        by_area={
            k: dict(gt=reference[k], hits=matched[k], recall=matched[k] / max(1, reference[k]))
            for k in ("small", "medium", "large")
        },
    )


def summarize(folder):
    report = read(folder / "run.json")
    dims, pair = {}, {m: {} for m in VARIANTS}
    for r in rows(folder / "pairs.csv"):
        i, m = int(r["image"]), r["model"]
        wh = int(r["width"]), int(r["height"])
        assert dims.setdefault(i, wh) == wh and i not in pair[m]
        pair[m][i] = r
        for b in ("cpu", "npu"):
            assert -1e-6 <= float(r[b + "_min"]) <= float(r[b + "_max"]) <= 1.000001
        assert all(
            math.isfinite(float(r[k])) and float(r[k]) >= 0
            for k in ("mae", "max_abs", "obj_mae", "class_mae")
        )
    assert report["images"] == len(dims) and report["checked"] == 4 * len(dims)
    assert all(set(p) == set(dims) for p in pair.values())
    gt = truth(folder / "truth.csv")
    assert set(gt) <= set(dims)
    stats = {"images": len(dims), "checked": report["checked"], "models": {}, "conversion": {}}
    for m in VARIANTS:
        all_boxes = {}
        for tag in ("cpu3", "npu"):
            key = m + "_" + tag
            preds = boxes(folder / (key + ".csv"), dims)
            assert sum(map(len, preds.values())) == report["detections"][key]
            all_boxes[tag] = preds
            stats["models"][key] = {
                f"{conf:.2f}/{iou:.2f}": match(gt, preds, conf, iou)
                for conf, iou in ((0.10, 0.5), (0.30, 0.5), (0.50, 0.5), (0.30, 0.75))
            }
        baseline = {
            i: [(cat, b, False, "all") for cat, s, b in det if s >= f32(0.3)]
            for i, det in all_boxes["cpu3"].items()
        }
        counts = match(baseline, all_boxes["npu"], 0.30, 0.95)
        data = list(pair[m].values())
        stats["conversion"][m] = dict(
            cpu=len([v for det in baseline.values() for v in det]),
            npu=counts["tp"] + counts["fp"],
            overlap95=counts["tp"],
            avg_mae=statistics.mean(float(r["mae"]) for r in data),
            avg_obj_mae=statistics.mean(float(r["obj_mae"]) for r in data),
            avg_class_mae=statistics.mean(float(r["class_mae"]) for r in data),
            max_abs=max(float(r["max_abs"]) for r in data),
            min_cpu=min(float(r["cpu_min"]) for r in data),
            min_npu=min(float(r["npu_min"]) for r in data),
            avg_gated=statistics.mean(int(r["npu_gated"]) for r in data),
        )
    return stats


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("folder", type=Path, nargs="?", default=Path("measurements/quality"))
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    s = summarize(args.folder)
    path = args.folder / "summary.json"
    if args.write:
        store(path, s)
    else:
        assert s == read(path)
    for name, values in s["models"].items():
        print(name, values["0.30/0.50"])
    print(s["conversion"])
