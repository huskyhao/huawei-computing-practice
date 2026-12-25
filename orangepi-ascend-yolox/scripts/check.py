"""Prerequisites for measured inference: objects, arrays, score range, postprocessing and NMS."""

from contextlib import ExitStack
import argparse
import numpy as np
from pathlib import Path
from detector import request, post, nms
from engine import initialize, CPU, NPU, OUTPUT
from fetch import ROOT
from plan import VARIANTS, SAMPLES, store


def compare(cpu, npu):
    assert cpu.shape == npu.shape == OUTPUT
    bounds = {}
    for name, tensor in (("cpu", cpu), ("npu", npu)):
        assert np.isfinite(tensor).all()
        lo, hi = float(tensor[..., 4:].min()), float(tensor[..., 4:].max())
        # Keep the raw scores. ORT produced small negative values even after sigmoid.
        if not (-1e-6 <= lo <= hi <= 1 + 1e-6):
            raise ValueError((name, lo, hi))
        bounds[name + "_min"], bounds[name + "_max"] = lo, hi
    delta = np.abs(npu - cpu)
    return dict(
        max_abs=float(delta.max()),
        mae=float(delta.mean(dtype=np.float64)),
        obj_mae=float(delta[..., 4].mean(dtype=np.float64)),
        class_mae=float(delta[..., 5:].mean(dtype=np.float64)),
        **bounds,
    )


def check(out):
    out.mkdir(parents=True, exist_ok=False)
    assert nms(np.array([[0, 0, 100, 100]] * 3), np.array([0.5, 0.7, 0.9]), np.array([1, 1, 2])) == [
        2,
        1,
    ]
    report = {}
    with ExitStack() as stack:
        report["device"] = initialize(stack)
        for variant in VARIANTS:
            engines = dict(cpu1=CPU(variant, 1), cpu3=CPU(variant, 3), npu=NPU(stack, variant))
            samples = report[variant] = dict(engines={k: e.info for k, e in engines.items()}, images={})
            for image, category in SAMPLES.items():
                b = (ROOT / "samples" / (image + ".png")).read_bytes()
                raw, boxes = {}, {}
                for key, engine in engines.items():
                    det, _, y, geom = request(engine, b)
                    assert post(y, geom, gated=False) == det
                    raw[key], boxes[key] = y, det
                    print(variant, key, image, det, flush=True)
                errors = compare(raw["cpu3"], raw["npu"])
                assert errors["mae"] < 0.02 and errors["obj_mae"] < 0.01
                assert all(any(d[0] == category for d in det) for det in boxes.values())
                samples["images"][image] = dict(boxes=boxes, geometry=geom, errors=errors)
                np.savez_compressed(out / f"{variant}_{image}.npz", **raw)
    store(out / "report.json", report)
    print("PASS: known objects, finite tensors, score gating and class-aware NMS")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path)
    check(cli.parse_args().out)
