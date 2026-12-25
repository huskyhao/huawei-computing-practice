"""Independent check against pycocotools' bbox matcher, without downloading photos."""

from argparse import ArgumentParser
from importlib.metadata import version
from pathlib import Path

from plan import read, store
from quality import KEYS, f32, rows, boxes

import numpy as np
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval


def verify(folder):
    dims = {int(r["image"]): (int(r["width"]), int(r["height"])) for r in rows(folder / "pairs.csv")}
    expected = read(folder / "summary.json")
    base = COCO()
    gt = [
        dict(
            id=j,
            image_id=int(r["image"]),
            category_id=int(r["category"]),
            area=float(r["area"]),
            iscrowd=int(r["crowd"]),
            bbox=[float(r[k]) for k in ("x", "y", "width", "height")],
        )
        for j, r in enumerate(rows(folder / "truth.csv"), 1)
    ]
    dets = {name: boxes(folder / (name + ".csv"), dims) for name in KEYS}
    # Include categories without a single GT in the pilot to count their false positives.
    categories = {a["category_id"] for a in gt}
    for pred in dets.values():
        categories.update(cat for values in pred.values() for cat, _, _ in values)
    base.dataset = dict(
        info={},
        images=[dict(id=i, width=w, height=h) for i, (w, h) in dims.items()],
        annotations=gt,
        categories=[dict(id=k) for k in sorted(categories)],
    )
    base.createIndex()
    summary = {"pycocotools": version("pycocotools"), "counts": {}}
    for key, pred in dets.items():
        flat = [
            dict(image_id=i, category_id=k, score=s, bbox=[x, y, x2 - x, y2 - y])
            for i, records in pred.items()
            for k, s, (x, y, x2, y2) in records
        ]
        test = COCOeval(base, base.loadRes(flat), "bbox")
        test.params.iouThrs = np.array([0.50, 0.75])
        test.params.areaRng = [test.params.areaRng[0]]
        test.params.areaRngLbl = ["all"]
        test.params.maxDets = [100]
        test.evaluate()
        valid = [r for r in test.evalImgs if r is not None]
        n_gt = sum(int((r["gtIgnore"] == 0).sum()) for r in valid)
        scores = np.concatenate([r["dtScores"] for r in valid])
        hits = np.concatenate([r["dtMatches"] for r in valid], axis=1) > 0
        ignore = np.concatenate([r["dtIgnore"] for r in valid], axis=1).astype(bool)
        summary["counts"][key] = {}
        for label, stat in expected["models"][key].items():
            score, iou = [float(x) for x in label.split("/")]
            j = [0.5, 0.75].index(iou)
            selected = scores >= f32(score)
            keep = selected & ~ignore[j]
            tp = int(np.sum(hits[j] & keep))
            result = dict(
                gt=n_gt,
                tp=tp,
                fp=int(keep.sum()) - tp,
                fn=n_gt - tp,
                ignored=int(np.sum(selected & ignore[j])),
            )
            assert result == {k: stat[k] for k in result}, (key, label, result, stat)
            summary["counts"][key][label] = result
        print(key, "matches the COCOeval counts")
    return summary


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("folder", nargs="?", type=Path, default=Path("measurements/quality"))
    cli.add_argument("--write", action="store_true")
    opt = cli.parse_args()
    result = verify(opt.folder)
    path = opt.folder / "coco_check.json"
    if opt.write:
        store(path, result)
    else:
        assert result["counts"] == read(path)["counts"]
