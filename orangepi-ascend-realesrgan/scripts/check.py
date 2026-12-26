"""Test the original PyTorch output, board CPU and pyACL on the same RGB probe."""
from contextlib import ExitStack
import hashlib
import io
import json
from pathlib import Path
import argparse

from PIL import Image
import numpy as np

from engine import CPU, NPU
from fetch import ROOT, digest
from upscale import tensor, pixels, process


def compare(a, b):
    assert a.shape == b.shape == (1, 3, 640, 640)
    d = np.abs(a.astype("float64") - b)
    err = np.abs(pixels(a).astype("int16") - pixels(b))
    return dict(mae=float(d.mean()), max=float(d.max()), p99=float(np.percentile(d, 99)),
                pixel_mae=float(err.mean()), pixel_max=int(err.max()), changed=int((err != 0).sum()))


def main(target):
    target.mkdir(exist_ok=False, parents=True)
    exp = json.loads((ROOT / "measurements/export.json").read_text())
    for key in ("rgb", "torch"):
        if digest(ROOT / f"models/{key}.npy") != exp[key + "_sha256"]:
            raise ValueError("reference data differs from export")
    rgb = np.load(ROOT / "models/rgb.npy")
    y = np.load(ROOT / "models/torch.npy")
    x = tensor(rgb)
    assert hashlib.sha256(rgb).hexdigest() == exp["samples"][0]["rgb_sha256"]
    assert x.min() == 0 and x.max() == 1 and x[0, 0, 0, 0] > 0.99
    cpu = CPU()
    z, cpu_ns = cpu.run(x)
    with ExitStack() as stack:
        npu = NPU(stack, 160, 160)
        v, npu_ns = npu.run(x)
        again, _ = npu.run(x)
        np.savez(target / "raw.npz", cpu=z, npu=v, torch=y, rgb=rgb)
        checks = dict(cpu=cpu.evidence, npu=npu.evidence, execute_rc=npu.execute_rc,
                      cpu_ns=cpu_ns, npu_ns=npu_ns, cpu_torch=compare(z, y),
                      npu_cpu=compare(v, z), npu_torch=compare(v, y), repeat=compare(v, again))
        checks["colors"] = {k: pixels(a)[90, [84, 300, 550]].tolist()
                            for k, a in [("torch", y), ("cpu", z), ("npu", v)]}
        print(json.dumps(checks, indent=2), flush=True)
        assert checks["cpu_torch"]["mae"] < 0.00002 and checks["npu_cpu"]["pixel_mae"] < 2.0
        assert all(np.argmax(c, axis=1).tolist() == [0, 1, 2] for c in checks["colors"].values())
        checks["shapes"] = []
        for w, h, mode in [(1, 1, "L"), (83, 61, "RGBA"), (128, 128, "RGB"),
                           (149, 83, "RGB"), (97, 251, "RGB")]:
            raw = io.BytesIO()
            Image.fromarray(np.resize(rgb, (h, w, 3))).convert(mode).save(raw, "PNG")
            output, rec = process(raw.getvalue(), npu, 16)
            with Image.open(io.BytesIO(output)) as im:
                im.load()
                assert im.size == (w*4, h*4)
                assert im.mode == ("RGBA" if mode == "RGBA" else "RGB")
            checks["shapes"].append(dict(source=mode, output=[4*w, 4*h], **rec))
        checks["calls"] = npu.calls
    (target / "check.json").write_text(json.dumps(checks, indent=2) + "\n")
    print("PASS", checks["calls"], "NPU calls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dest", type=Path)
    main(parser.parse_args().dest)
