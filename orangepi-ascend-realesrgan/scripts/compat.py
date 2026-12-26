"""Extra tests for orientation and transparency on the tutorial's 160 x 160 OM."""
import argparse
from contextlib import ExitStack
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageOps

from engine import NPU
from upscale import process


def probes():
    rng=np.random.default_rng(731)
    rgba=Image.fromarray(rng.integers(0,256,(75,151,4),dtype=np.uint8))
    raw=io.BytesIO()
    rgba.save(raw,"PNG")
    yield "alpha",raw.getvalue(),(604,300)
    raw=io.BytesIO()
    exif=Image.Exif()
    exif[274]=6
    rgba.convert("RGB").save(raw,"JPEG",quality=92,exif=exif)
    yield "orientation",raw.getvalue(),(300,604)
    raw=io.BytesIO()
    img=rgba.convert("RGB").quantize(32)
    img.save(raw,"PNG",transparency=0)
    yield "palette",raw.getvalue(),(604,300)


def run(out):
    records=[]
    with ExitStack() as stack:
        model=NPU(stack,160,160)
        for name,raw,expected in probes():
            result,info=process(raw,model,16)
            with Image.open(io.BytesIO(result)) as im, Image.open(io.BytesIO(raw)) as src:
                im.load()
                orient=ImageOps.exif_transpose(src)
                assert im.size==expected and info["execute_rc"]==0
                if name=="orientation":
                    assert im.mode=="RGB" and not im.getexif().get(274)
                    # The same decoded and rotated pixels, now with no EXIF, must give the same PNG.
                    stripped=io.BytesIO()
                    plain=Image.fromarray(np.array(orient))
                    plain.save(stripped,"PNG")
                    output,_=process(stripped.getvalue(),model,16)
                    assert output==result
                    match="rotated_rgb"
                else:
                    plane=orient.convert("RGBA").getchannel("A").resize(expected,Image.Resampling.BICUBIC)
                    assert im.mode=="RGBA" and plane.getextrema()[0]!=plane.getextrema()[1]
                    assert im.getchannel("A").tobytes()==plane.tobytes()
                    match="alpha"
                records.append(dict(case=name,output=list(im.size),mode=im.mode,verified=match,
                                    input_sha256=hashlib.sha256(raw).hexdigest(),**info))
        data=dict(model=model.evidence,calls=model.calls,checks=records)
    with out.open("x") as f:
        print(json.dumps(data,indent=2),file=f)
    print("PASS",len(records),"checks",data["calls"],"NPU calls")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    run(parser.parse_args().out)
