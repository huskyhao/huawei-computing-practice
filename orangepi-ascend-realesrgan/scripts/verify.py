"""Offline release checks. Run python -B scripts/verify.py, with assertions enabled."""
import hashlib
import json
import math
from pathlib import Path
import re
import struct
from urllib.parse import urlsplit,unquote

from analysis import report,RESULTS
import tables
from records import ROOT,load,lines

def compare(a,b):
    if isinstance(a,dict):
        assert a.keys()==b.keys(),(a.keys(),b.keys())
        for k in a:
            compare(a[k],b[k])
    elif isinstance(a,list):
        for x,y in zip(a,b,strict=True):
            compare(x,y)
    elif isinstance(a,float):
        assert math.isfinite(a) and math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12),(a,b)
    else:
        assert a==b,(a,b)


def manifest():
    path=ROOT/"manifest-sha256.txt"
    if not path.exists():
        raise FileNotFoundError(path)
    assert path.is_file() and not path.is_symlink()
    records={}
    for line in path.read_text("utf8").splitlines():
        checksum,name=line.split("  ",1)
        target=ROOT/name
        assert name not in records and target.is_file() and not target.is_symlink()
        assert target.resolve().is_relative_to(ROOT.resolve())
        assert hashlib.sha256(target.read_bytes()).hexdigest()==checksum, name
        records[name]=checksum
    assert {"blog.md","metadata.json","README.md","sources.md","scripts/verify.py",
            "results/summary.json","results/tables.md"}<=records.keys()
    for name in records:
        if not name.endswith(".md"):
            continue
        body=(ROOT/name).read_text("utf8")
        for url in re.findall(r"!?\[[^\]\n]+\]\(([^\s]+?)\)",body):
            if url.startswith("https://"):
                continue
            rel=unquote(urlsplit(url).path)
            if rel:
                item=((ROOT/name).parent/rel).resolve()
                assert item.is_relative_to(ROOT.resolve()) and item.exists(),(name,url)
                if item.is_file():
                    # The checksum file itself cannot also contain its own digest.
                    assert item==path or item.relative_to(ROOT).as_posix() in records,(name,url)
    print("SHA-256 and local references",len(records))
    return records


def metadata(expected,headings):
    data=json.loads((ROOT/"metadata.json").read_text("utf8"))
    assert data==expected
    blog=(ROOT/"blog.md").read_text("utf8")
    assert re.findall(r"^# (.+)$",blog,re.M)==[expected["title"]]
    assert re.findall(r"^## (.+)$",blog,re.M)==headings
    assert not re.search(r"20\d\d[-/年]\d{1,2}|\d{1,2}:\d{2}:\d{2}",blog)
    for path in re.findall(r"!\[[^\]]*\]\(([^)]+)\)",blog):
        assert path.startswith("assets/") and path.endswith(".png")
        data=(ROOT/path).read_bytes()
        assert data[:8]==b"\x89PNG\r\n\x1a\n" and min(struct.unpack(">II",data[16:24]))>=200
    return blog,(ROOT/"README.md").read_text("utf8")


def main():
    if not __debug__:
        raise RuntimeError("Do not disable assertions")
    idx=manifest()
    d=report()
    compare(d,json.loads((RESULTS/"summary.json").read_text("utf8")))
    from records import ASSETS,DATA,png
    from plan import PHOTOS
    from fetch import FILES,digest
    blog,readme=metadata({"title":"昇腾 310B1 部署Real-ESRGAN 实战","category":"昇腾",
        "tags":["Real-ESRGAN","Ascend310B1","CANN","pyACL","图像超分辨率"]},
        ["一、部署环境","二、部署 Real-ESRGAN","三、放大自己的图片","四、最终效果"])
    assert tables.deploy(d) in blog and tables.speed(d) in readme and tables.seam(d) in readme
    assert tables.score(d,True) in readme and tables.appendix(d)==(RESULTS/"tables.md").read_text("utf8")
    assert d["counts"]["formal"]["samples"]==1728 and d["counts"]["formal"]["warmed"]==128
    assert d["counts"]["quality"]["samples"]==250 and d["counts"]["pilot"]["samples"]==30
    sources=(ROOT/"sources.md").read_text("utf8")
    assert all(s in sources for url,s in FILES.values()) and load("export.json")["onnx_sha256"] in sources
    photos=load("photos.json")
    commons=load("commons.json")
    assert [r["name"] for r in commons]==PHOTOS
    for r in commons:
        info=photos[r["name"]]
        assert r["commons_id"]==info["id"] and r["license"]==info["license"]=="CC0"
        assert r["original_sha256"]==info["sha256"] and not r["attribution_required"]
        assert r["page"]=="https://commons.wikimedia.org/?curid="+str(info["id"])
        assert re.fullmatch("[a-f0-9]{40}",r["original_sha1"])
    retained=0
    for i in range(12):
        record=load(f"quality/block{i:03d}.json")
        for s in record["steps"]:
            if s["warm"]:
                continue
            backend=record["order"]["backend"]
            pad="full" if s["whole"] else s["pad"]
            if s["name"]=="board" or (s["name"],pad,backend)==("photo05",16,"npu"):
                filename=f"{backend}_{pad}_{s['name']}.png"
                assert "assets/"+filename in idx
                assert s["sha256"]==png(ASSETS/filename,s["width"]*4,s["height"]*4)
                retained+=1
    assert retained==11
    assert png(ASSETS/"reference_photo05.png",1024,768)==load("prepared.json")["photo05"]["hr"]
    for image in ("details","seams","heatmap","latency","stages","quality","butterfly","bicubic"):
        assert f"assets/{image}.png" in idx
    repeat=load("replay/check.json")
    build=load("replay/x4_160x160.json")
    result=load("replay/cli.json")
    compat=load("replay/compat.json")
    assert build["atc_rc"]==0 and build["onnx_sha256"]==load("export.json")["onnx_sha256"]
    assert repeat["npu"]["sha256"]==result["model"]["sha256"]==compat["model"]["sha256"]==build["om_sha256"]
    assert repeat["execute_rc"]==0 and repeat["npu_cpu"]["pixel_mae"]<2 and repeat["calls"]==9
    assert result["result"]["execute_rc"]==0 and result["output"]==[1280,960] and result["result"]["tiles"]==6
    assert result["result"]["sha256"]==digest(ASSETS/"npu_16_board.png")
    assert [t["verified"] for t in compat["checks"]]==["alpha","rotated_rgb","alpha"]
    assert all(t["execute_rc"]==0 for t in compat["checks"])
    print("PASS six OM builds, probes, pilot, quality and",d["counts"]["formal"]["samples"],
          "timings, 275 quality rows, retained PNGs, tables, tutorial, independent deployment")


if __name__=="__main__":
    main()
