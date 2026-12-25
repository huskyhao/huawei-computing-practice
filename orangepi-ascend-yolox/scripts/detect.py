"""Command line entry point. One model load per invocation."""

from contextlib import ExitStack
from pathlib import Path
import argparse
import json
import sys
import cv2

from engine import CPU, NPU, initialize
from detector import request, decode, COCO, NAMES


def write_overlay(path, body, detections):
    """Separate visualization step, excluded from all benchmark timings."""
    canvas = decode(body)
    for index, (category, prob, x0, y0, x1, y1) in enumerate(detections):
        label = f"{NAMES[COCO.index(category)]} {prob:.2f}"
        color = [(115, 245, 70), (50, 210, 255), (238, 125, 255)][index % 3]
        h, w = canvas.shape[:2]
        left, top = min(w - 1, round(x0)), min(h - 1, round(y0))
        corner = (min(w - 1, round(x1)), min(h - 1, round(y1)))
        cv2.rectangle(canvas, (left, top), corner, color, 2)
        anchor = (max(0, min(left + 3, w - 145)), min(h - 3, top + 18))
        for ink, thickness in [((10, 10, 10), 3), (color, 1)]:
            cv2.putText(
                canvas, label, anchor, cv2.FONT_HERSHEY_SIMPLEX, 0.54, ink, thickness, cv2.LINE_AA
            )
    ok, b = cv2.imencode(".png", canvas)
    if not ok:
        raise OSError("PNG encoding failed")
    with path.open("xb") as f:
        f.write(b.tobytes())


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("images", nargs="+", type=Path)
    cli.add_argument("--model", choices=("nano", "tiny"), default="tiny")
    cli.add_argument("--backend", choices=("npu", "cpu"), default="npu")
    cli.add_argument("--threads", type=int, choices=(1, 2, 3), default=3)
    cli.add_argument("--score", type=float, default=0.30)
    cli.add_argument("--out-dir", type=Path, help="save labelled PNGs after detection")
    args = cli.parse_args()
    if not 0 < args.score <= 1:
        cli.error("score must be in (0,1]")
    if args.out_dir:
        args.out_dir.mkdir(parents=True, exist_ok=False)
    with ExitStack() as stack:
        if args.backend == "npu":
            print(initialize(stack), file=sys.stderr)
            engine = NPU(stack, args.model)
        else:
            engine = CPU(args.model, args.threads)
        print(engine.info, file=sys.stderr)
        for i, p in enumerate(args.images):
            b = p.read_bytes()
            out, timing, *_ = request(engine, b, threshold=args.score)
            if args.out_dir:
                write_overlay(args.out_dir / f"{i:03d}-{p.stem}.png", b, out)
            print(
                json.dumps(
                    dict(
                        image=p.name,
                        detections=[
                            dict(label=NAMES[COCO.index(k)], score=score, xyxy=box)
                            for k, score, *box in out
                        ],
                        timing=timing,
                    )
                )
            )
