"""Audit raw records with Python's standard library only."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import struct

from fetch import ROOT, FILES, REV, digest
from plan import PADS, PHOTOS, SAMPLES, BAND, BORDER, plan

DATA=ROOT/"measurements"
ASSETS=ROOT/"assets"
STAGES=("decode","tile","copy_in","execute","copy_out","stitch","encode","other")
BACKENDS=("cpu","npu")


def load(path):
    return json.loads((DATA/path).read_text("utf8"))


def lines(path):
    return [json.loads(s) for s in (DATA/path).read_text("utf8").splitlines()]


def valid(sha):
    return bool(re.fullmatch("[a-f0-9]{64}",sha))


def png(path,w,h):
    raw=path.read_bytes()
    assert raw[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",raw[16:24])==(w,h)
    assert raw[24:26]==b"\x08\x02"
    return digest(path)


def inputs():
    photos=load("photos.json")
    prepared=load("prepared.json")
    assert list(photos)==list(prepared)==PHOTOS
    assert len({r["sha256"] for r in photos.values()})==len({r["id"] for r in photos.values()})==24
    hashes={"board":png(ASSETS/"input.png",320,240)}
    png(ASSETS/"reference.png",1280,960)
    for key,r in photos.items():
        assert r["license"]=="CC0" and valid(r["sha256"]) and r["url"].startswith("https://upload.wikimedia.org/")
        assert min(r["width"],r["height"],r["bytes"])>0
        hashes[key]=png(ASSETS/f"photos/{key}.png",256,192)
        assert prepared[key]["lr"]==hashes[key] and valid(prepared[key]["hr"])
        orig=ROOT/"private/commons"/(str(r["id"])+".jpg")
        if orig.exists():
            assert digest(orig)==r["sha256"]
    return hashes


def engine(info,h,w,models):
    if info["backend"]=="cpu":
        assert info["ort"]=="1.18.1" and info["provider"]=="CPUExecutionProvider" and info["threads"]==2
        assert info["sha256"]==models["cpu"]
    else:
        assert info["backend"]=="npu" and info["soc"]=="Ascend310B1"
        assert info["run_mode"]==info["init_rc"]==info["load_rc"]==0
        assert info["input"]==[1,3,h,w] and info["output"]==[1,3,h*4,w*4]
        assert info["input_bytes"]==h*w*12 and info["output_bytes"]==h*w*192
        assert info["sha256"]==models[h,w] and 0<info["init_ns"]<info["ready_ns"]
    assert info["ready_ns"]>=info["load_ns"]>0


def conversions():
    exp=load("export.json")
    assert exp["revision"]==REV and exp["files"]=={k:v[1] for k,v in FILES.items()}
    assert exp["opset"]==13 and exp["denoise"]==1 and exp["operators"]["Conv"]==34
    assert exp["operators"]["PRelu"]==33 and exp["operators"]["DepthToSpace"]==1
    assert [s["shape"][2:] for s in exp["samples"]]==[[160,160],[53,91],[192,256]]
    for s in exp["samples"]:
        n,c,h,w=s["shape"]
        assert (n,c)==(1,3) and s["out"]==[1,3,4*h,4*w] and s["max"]<.003 and s["mae"]<2e-5
    models={"cpu":exp["onnx_sha256"]}
    local={**exp["files"],"x4.onnx":models["cpu"],"torch.npy":exp["torch_sha256"],"rgb.npy":exp["rgb_sha256"]}
    for h,w in [(128+2*p,128+2*p) for p in PADS]+[(192,256),(240,320)]:
        tag=f"x4_{h}x{w}"
        data=load(tag+".json")
        assert (data["height"],data["width"])==(h,w)
        assert data["atc_rc"]==0 and data["ns"]>0 and data["om_bytes"]>0
        assert data["onnx_sha256"]==models["cpu"] and valid(data["om_sha256"])
        assert data["argv"]==["atc","--model=../../models/x4.onnx","--framework=5",
                              "--input_format=NCHW",f"--input_shape=rgb:1,3,{h},{w}",
                              "--soc_version=Ascend310B1","--output=../../models/"+tag]
        models[h,w]=data["om_sha256"]
        local[tag+".om"]=data["om_sha256"]
    for name,checksum in local.items():
        path=ROOT/"models"/name
        assert valid(checksum)
        if path.exists():
            assert digest(path)==checksum
    tests=load("check/check.json")
    for b in BACKENDS:
        engine(tests[b],160,160,models)
    assert tests["repeat"]["max"]==0 and tests["calls"]==9 and tests["execute_rc"]==0
    assert tests["cpu_torch"]["mae"]<2e-5 and tests["npu_cpu"]["pixel_mae"]<2
    for colors in tests["colors"].values():
        assert [c.index(max(c)) for c in colors]==[0,1,2]
    assert [(r["source"],r["width"],r["height"]) for r in tests["shapes"]]==[
        ("L",1,1),("RGBA",83,61),("RGB",128,128),("RGB",149,83),("RGB",97,251)]
    for r in tests["shapes"]:
        assert r["output"]==[4*r["width"],4*r["height"]] and r["execute_rc"]==0
        assert r["tiles"]==math.ceil(r["width"]/128)*math.ceil(r["height"]/128)
    return models


def blocks(mode,models,hashes):
    base=DATA/mode
    design=list(plan(mode))
    assert load(mode+"/inputs.json")==hashes
    assert len(list(base.glob("block*.json")))==len(design)
    status=lines(mode+"/health.jsonl")
    assert len(status)==len(design)+1
    for i,h in enumerate(status):
        assert i==h["block"] and h["temp_c"]<75 and h["available_kib"]>=3*1024**2
        assert h["log_free"]>=8*1024**2 and not set(h["health"])-{"80E3A203","0"}
    raw=[]
    for i,spec in enumerate(design):
        r=load(f"{mode}/block{i:03d}.json")
        assert spec==r["order"] and r["block"]==i and r["affinity"]==[0,1,2]
        b=spec["backend"]
        assert b==r["model"]["backend"]
        key=spec["key"]
        whole=isinstance(key,str)
        pad=0 if whole else key
        side=128+2*pad
        h,w={"board":(240,320),"photos":(192,256)}.get(key,(side,side))
        engine(r["model"],h,w,models)
        order=spec["samples"]
        warm=order[:2]
        assert r["calls"]==sum(s["tiles"] for s in r["steps"])
        for j,(s,name) in enumerate(zip(r["steps"],warm+order,strict=True)):
            assert s["name"]==name and s["index"]==j and s["warm"]==(j<len(warm))
            assert s["whole"]==whole and s["pad"]==pad
            assert (s["width"],s["height"])==((320,240) if name=="board" else (256,192))
            assert s["tiles"]==(1 if whole else 6 if name=="board" else 4)
            assert s["input_pixels"]==s["tiles"]*h*w
            assert valid(s["sha256"]) and s["png_bytes"]>0
            assert s["execute_rc"]==(None if b=="cpu" else 0)
            assert min(s[k] for k in STAGES)>=0 and s["ns"]==sum(s[k] for k in STAGES)
            assert 0<s["rss_kib"]<=r["peak_kib"] and min(s["execute"],s["cpu_ns"])>0
            assert (s["copy_in"]==s["copy_out"]==0)==(b=="cpu")
            if mode!="formal" and not s["warm"] and (base/"images").exists():
                img=base/f"images/{b}_{'full' if whole else key}_{name}.png"
                assert png(img,s["width"]*4,s["height"]*4)==s["sha256"]
        raw.append(r)
    return raw,status


def zones(h,w):
    def size(side):
        return sum(1 for i in range(BORDER,side-BORDER)
                   if any(edge-BAND<=i<edge+BAND for edge in range(512,side,512)))
    a,b=h-2*BORDER,w-2*BORDER
    inside=a*b
    other=(a-size(h))*(b-size(w))
    return dict(seam=(inside-other)*3,other=other*3,outside=(h*w-inside)*3)


def quality():
    rows=lines("quality.jsonl")
    assert len(rows)==275
    expected={(n,b,k) for n in SAMPLES for b in BACKENDS for k in ("full",*PADS)}
    expected.update((n,"bicubic","full") for n in SAMPLES)
    assert {(r["name"],r["backend"],r["key"]) for r in rows}==expected
    regions={board:zones(*( (960,1280) if board else (768,1024) )) for board in (True,False)}
    for r in rows:
        counts=regions[r["name"]=="board"]
        assert r["count"]==sum(counts.values()) and 0<r["sse"]<=r["count"]*255**2
        assert -1<=r["ssim"]<=1
        if r["key"]!="full":
            assert {k:v["count"] for k,v in r["zones"].items()}==counts
        if r["backend"]=="npu":
            assert r["cross"]["count"]==r["count"]
        for area in list(r.get("zones",{}).values())+([r["cross"]] if "cross" in r else []):
            assert 0<=area["maximum"]<=255 and area["maximum"]<=area["sum"]<=area["count"]*area["maximum"]
    return rows


def read_all():
    if not __debug__:
        raise RuntimeError("Do not disable assertions")
    hashes=inputs()
    models=conversions()
    runs={mode:blocks(mode,models,hashes) for mode in ("pilot","quality","formal")}
    outputs=defaultdict(set)
    for mode,(run,_) in runs.items():
        for block in run:
            for r in block["steps"]:
                label=(block["order"]["backend"],"full" if r["whole"] else r["pad"],r["name"])
                outputs[label].add(r["sha256"])
    assert len(outputs)==250
    assert all(len(v)==1 for v in outputs.values()), "investigate non-identical PNGs"
    return runs,quality(),{k:next(iter(v)) for k,v in outputs.items()}
