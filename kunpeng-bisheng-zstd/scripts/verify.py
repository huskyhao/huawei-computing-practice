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
    import archives
    from records import valid
    from config import NAMES,TOOLS,SETS
    blog,readme=metadata({"title":"鲲鹏服务器横向对比毕昇和 GCC 编译 Zstandard","category":"鲲鹏",
        "tags":["毕昇编译器","GCC","AArch64","Zstandard","多线程","NUMA"]},
        ["一、实验目的","二、实验内容","三、实验结论"])
    assert re.findall(r"^### (.+)$",blog,re.M)==["2.1 实验平台与软件版本","2.2 编译器与实验变量",
        "2.3 源码构建与正确性验证","2.4 测试方法","2.5 实验结果","2.6 结果分析"]
    for fn in (tables.inputs,tables.builds,tables.sizes,tables.single,tables.threaded,tables.cli,
               tables.io_short,tables.counters,tables.buffers,tables.stack,tables.sequence_table):
        assert fn(d) in blog,fn.__name__
    assert tables.build_appendix(d)==(RESULTS/"tables.md").read_text("utf8")
    assert tables.mixed(d,True) in blog and tables.scheduled(d) in readme
    assert d["counts"]=={"build":40,"runtime":792,"io":280,"pmu":112,"profiles":8,"trace":12,
                         "api":112,"window":56,"dispatch":24,"mix":168,"schedule":20,"sequence":128}
    assert {x["n"] for x in d["runtime"].values()}=={11}
    identity=load("identity")
    assert set(identity["builds"])==set(NAMES)
    from relocate import verify as verify_relocation
    verify_relocation(load("relocation"), identity, load("corpus"))
    verification=load("archives")
    assert verification["pins"]==archives.PINS and verification["zstd_files"]==637
    assert verification["units"]==41 and verification["cpython_files"]==4808
    sources=(ROOT/"sources.md").read_text("utf8")
    assert all(checksum in sources for checksum in archives.PINS.values())
    for key in SETS:
        for field in ("sha256","files"):
            assert verification["tars"][key][field]==d["corpus"][key][field]
    test=load("roundtrip")
    assert test["verified_files"]==637 and test["rc"]==0
    for name in ("encoder","decoder"):
        assert test[name+"_sha256"]==identity["builds"][test[name]]["cli"]
    assert all(valid(v) for v in test["sha256"].values())
    assert test["sha256"]["src.tar"]==test["sha256"]["restore.tar"] and test["tar_bytes"]>test["compressed_bytes"]>0
    for f in ("paired","scaling","timeline","build"):
        assert "assets/"+f+".png" in idx
    print("PASS built programs, 8 upstream test runs and 28 cross-checks,",
          d["counts"],"summary, tables, article and round trip")


if __name__=="__main__":
    main()
