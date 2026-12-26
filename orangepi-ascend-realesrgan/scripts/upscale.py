"""Fourfold still-image enlargement on an integrated Ascend310B1 or ONNX Runtime."""
import argparse
from contextlib import ExitStack
import hashlib
import io
import json
from pathlib import Path
import resource
import time

import numpy as np
from PIL import Image, ImageOps

from engine import NPU, CPU, tick

PADS = (0, 8, 16, 32)
TILE = 128
STAGES = ("decode", "tile", "copy_in", "execute", "copy_out", "stitch", "encode", "other")


def tensor(patch):
    return np.ascontiguousarray(patch.transpose(2, 0, 1)[None], dtype=np.float32) / 255


def pixels(y):
    if not np.isfinite(y).all():
        raise ValueError("non-finite output")
    return np.rint(y[0].clip(0, 1) * 255).astype(np.uint8).transpose(1, 2, 0)


def process(raw, model, pad, whole=False):
    """From compressed bytes in RAM to PNG bytes in RAM. No file I/O here."""
    cpu0 = time.process_time_ns()
    t0 = tick()
    with Image.open(io.BytesIO(raw)) as source:
        im = ImageOps.exif_transpose(source)
        has_alpha = "A" in im.getbands() or "transparency" in im.info
        alpha = im.convert("RGBA").getchannel("A") if has_alpha else None
        rgb = np.asarray(im.convert("RGB"))
    h, w = rgb.shape[:2]
    t1 = tick()
    rows, cols = (1, 1) if whole else ((h+TILE-1)//TILE, (w+TILE-1)//TILE)
    if whole:
        pad, th, tw, frame = 0, h, w, rgb
    else:
        th = tw = TILE
        frame = np.pad(rgb, ((pad, rows*th-h+pad), (pad, cols*tw-w+pad), (0, 0)), mode="edge")
    out = np.empty((4*h, 4*w, 3), np.uint8)
    stage = dict.fromkeys(STAGES, 0)
    stage["decode"] = t1 - t0
    stage["tile"] = tick() - t1
    for i in range(rows):
        for j in range(cols):
            t2 = tick()
            y0, x0 = i*th, j*tw
            hh, ww = min(th, h-y0), min(tw, w-x0)
            x = tensor(frame[y0:y0+th+2*pad, x0:x0+tw+2*pad])
            stage["tile"] += tick() - t2
            z, costs = model.run(x)
            t3 = tick()
            q = pad * 4
            out[4*y0:4*(y0+hh), 4*x0:4*(x0+ww)] = pixels(z[:, :, q:q+4*hh, q:q+4*ww])
            stage["stitch"] += tick()-t3
            for key, ns in zip(("copy_in", "execute", "copy_out"), costs):
                stage[key] += ns
    t4 = tick()
    enlarged = Image.fromarray(out)
    if alpha is not None:
        enlarged.putalpha(alpha.resize(enlarged.size, Image.Resampling.BICUBIC))
    stream = io.BytesIO()
    enlarged.save(stream, "PNG", compress_level=3)
    data = stream.getvalue()
    end = tick()
    cpu = time.process_time_ns() - cpu0
    stage["encode"] = end-t4
    total = end-t0
    stage["other"] = total-sum(stage.values())
    entry = dict(width=w, height=h, tiles=rows*cols, pad=pad, whole=whole,
                 input_pixels=rows*cols*(th+2*pad)*(tw+2*pad), ns=total,
                 cpu_ns=cpu, rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                 sha256=hashlib.sha256(data).hexdigest(), png_bytes=len(data),
                 execute_rc=model.execute_rc, **stage)
    return data, entry


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--backend", choices=["cpu", "npu"], default="npu")
    p.add_argument("--pad", type=int, choices=PADS, default=16)
    p.add_argument("--threads", type=int, default=2)
    args = p.parse_args()
    if args.output.suffix.lower() != ".png" or args.threads < 1:
        p.error("use a new .png file and a positive CPU thread count")
    if args.output.exists():
        raise FileExistsError(args.output)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    raw = args.input.read_bytes()
    side = TILE + 2*args.pad
    with ExitStack() as stack:
        model = NPU(stack, side, side) if args.backend == "npu" else CPU(args.threads)
        data, stats = process(raw, model, args.pad)
        with args.output.open("xb") as f:
            f.write(data)
        print(json.dumps(dict(model=model.evidence, result=stats,
                              output=[stats["width"]*4, stats["height"]*4]), indent=2))


if __name__ == "__main__":
    main()
