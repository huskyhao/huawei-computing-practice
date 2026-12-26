"""Recompute the board probe errors without importing CANN, ORT or torch."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np


def rgb(y):
    return np.rint(y[0].clip(0,1)*255).astype(np.uint8).transpose(1,2,0)


def check(raw,report,export):
    exp=json.loads(export.read_text("utf8"))
    data=json.loads(report.read_text("utf8"))
    with np.load(raw,allow_pickle=False) as bundle:
        probe=bundle["rgb"]
        assert probe.shape==(160,160,3) and probe.dtype==np.uint8
        assert hashlib.sha256(probe).hexdigest()==exp["samples"][0]["rgb_sha256"]
        for k in ("npu","cpu","torch"):
            x=bundle[k]
            assert x.shape==(1,3,640,640) and x.dtype==np.float32 and np.isfinite(x).all()
            assert rgb(x)[90,[84,300,550]].tolist()==data["colors"][k]
        for pair in ("npu_cpu","cpu_torch","npu_torch"):
            a,b=[bundle[k] for k in pair.split("_")]
            float_err=np.abs(a.astype("float64")-b)
            pixel_err=np.abs(rgb(a).astype("int16")-rgb(b))
            stats=data[pair]
            assert stats["max"]==float_err.max() and abs(stats["mae"]-float_err.mean())<1e-12
            assert abs(stats["p99"]-np.percentile(float_err,99))<1e-12
            assert stats["pixel_max"]==pixel_err.max() and stats["changed"]==np.count_nonzero(pixel_err)
            assert abs(stats["pixel_mae"]-pixel_err.mean())<1e-12
            print(pair,"MAE",stats["mae"],"8-bit MAE",stats["pixel_mae"])
    print("PASS",hashlib.sha256(raw.read_bytes()).hexdigest())


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--export",type=Path,default=Path("measurements/export.json"))
    args=parser.parse_args()
    check(args.folder/"raw.npz",args.folder/"check.json",args.export)
