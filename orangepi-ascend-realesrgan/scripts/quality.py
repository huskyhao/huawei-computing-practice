"""Compute quality and seam metrics from actual 8-bit outputs. Not used for timing."""
import argparse
import json
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity
from plan import BAND, BORDER, PHOTOS, SAMPLES, PADS
from fetch import ROOT, digest


@lru_cache(None)
def regions(h,w):
    y,x = np.ogrid[:h,:w]
    inside = (x>=BORDER)&(x<w-BORDER)&(y>=BORDER)&(y<h-BORDER)
    zone = np.zeros((h,w),bool)
    for edge in range(512,w,512):
        zone[:,edge-BAND:edge+BAND] = True
    for edge in range(512,h,512):
        zone[edge-BAND:edge+BAND,:] = True
    return dict(seam=inside & zone, other=inside & ~zone, outside=~inside)


def difference(a,b):
    diff = np.abs(a.astype(np.int16)-b)
    return dict(sum=int(diff.sum()),count=int(diff.size),maximum=int(diff.max()))


def stitch(a,b):
    diff = np.abs(a.astype(np.int16)-b)
    return {name:dict(sum=int(diff[mask].sum()), count=int(mask.sum()*3),maximum=int(diff[mask].max()))
            for name,mask in regions(*a.shape[:2]).items()}


def compare(pred,true):
    assert pred.shape==true.shape and pred.ndim==3 and pred.dtype==true.dtype==np.uint8
    err = pred.astype(np.int32)-true
    ssim = structural_similarity(true,pred,channel_axis=2,data_range=255,
                                 gaussian_weights=True,sigma=1.5,use_sample_covariance=False,win_size=11)
    return dict(sse=int((err*err).sum(dtype=np.int64)),count=int(err.size),ssim=float(ssim))


def read(p):
    with Image.open(p) as im:
        assert im.mode=="RGB"
        return np.asarray(im)


def analyze(folder,refs):
    manifest=json.loads((ROOT/"measurements/prepared.json").read_text())
    expected={}
    for block in sorted(folder.glob("block*.json")):
        report=json.loads(block.read_text())
        for r in report["steps"]:
            if not r["warm"]:
                expected[report["order"]["backend"], "full" if r["whole"] else str(r["pad"]), r["name"]]=r["sha256"]
    assert len(expected)==250
    def get(backend,key,name):
        path=folder/f"images/{backend}_{key}_{name}.png"
        if digest(path)!=expected[backend,str(key),name]:
            raise ValueError(path)
        return read(path)
    for name in SAMPLES:
        if name=="board":
            hr,lr=ROOT/"assets/reference.png",ROOT/"assets/input.png"
        else:
            hr,lr=refs/(name+".png"),ROOT/"assets/photos"/(name+".png")
            assert manifest[name]==dict(hr=digest(hr),lr=digest(lr))
        target=read(hr)
        h,w=target.shape[:2]
        with Image.open(lr) as src:
            assert src.size==(w//4,h//4)
            bic=np.asarray(src.resize((w,h),Image.Resampling.BICUBIC))
        base={b:get(b,"full",name) for b in ("npu","cpu")}
        yield dict(name=name,backend="bicubic",key="full",**compare(bic,target))
        for key in ("full",*PADS):
            model=base if key=="full" else {b:get(b,key,name) for b in base}
            for b in ("npu","cpu"):
                row=dict(name=name,backend=b,key=key,**compare(model[b],target))
                if key!="full":
                    row["zones"]=stitch(model[b],base[b])
                if b=="npu":
                    row["cross"]=difference(model[b],model["cpu"])
                yield row
        print(name,"checked",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("--refs",type=Path,default=Path("private/prepared/references"))
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    rows=list(analyze(args.run,args.refs))
    if args.out:
        with args.out.open("x",encoding="utf8",newline="\n") as f:
            for r in rows:
                print(json.dumps(r,separators=(",",":")),file=f)
    else:
        saved=[json.loads(s) for s in (ROOT/"measurements/quality.jsonl").read_text().splitlines()]
        assert rows==saved
    print("PASS",len(rows),"rows")
