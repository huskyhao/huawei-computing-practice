"""Offline release audit, standard library only (Python 3.10 or newer)."""
import re
import struct

from analyze import load, summarize, tables
from compare import verify as check_paths
from fetch import ROOT, digest
from limits import check as check_fields
from route import check as check_route, table


def main():
    if not __debug__:
        raise ValueError("Run Python without -O")
    manifest = ROOT/"manifest-sha256.txt"
    entries = manifest.read_text(encoding="utf-8").splitlines()
    assert len(entries) == len(set(entries))
    for line in entries:
        sha, name = line.split("  ", 1)
        path = ROOT/name
        assert path.resolve().is_relative_to(ROOT)
        assert digest(path) == sha, path
    meta = load(ROOT/"metadata.json")
    blog = (ROOT/"blog.md").read_text(encoding="utf-8")
    assert blog.startswith("# "+meta["title"]+"\n")
    assert meta["category"] == "昇腾" and 3 <= len(set(meta["tags"])) <= 6
    assert re.findall(r"^### (2\.[1-6]) ",blog,re.M) == [f"2.{i}" for i in range(1,7)]
    for caption in ("一、实验目的","二、实验内容","三、实验结论"):
        assert "\n## "+caption+"\n" in blog
    for label,n in (("pilot",72),("formal",3888)):
        result = summarize(label)
        folder = ROOT/"measurements"/label
        assert result["requests"] == n and result == load(folder/"summary.json")
        run = load(folder/"run.json")
        assert run["affinity"] == [0,1,2]
        assert run["args"] == dict(label=label, pilot=label=="pilot",
                                  rounds=2 if label=="pilot" else 9,
                                  warmup=3 if label=="pilot" else 12)
    for line in tables(result):
        assert line in blog
    index = {x["id"]:x for x in load(ROOT/"corpus/index.json")["rows"]}
    folder = ROOT/"measurements/route"
    route = check_route(folder,index)
    assert route == load(folder/"summary.json") and table(route) in blog
    assert check_fields(ROOT/"measurements/fields.json") in blog
    contrast = check_paths()
    assert contrast["320"]["path_changes"] == 1 and contrast["160"]["path_changes"] == 0
    assert all(v["text_changes"] == 0 for v in contrast.values())
    for ref in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", blog):
        png = (ROOT/ref).read_bytes()
        assert png.startswith(b"\x89PNG\r\n\x1a\n")
        assert min(struct.unpack(">II", png[16:24])) >= 600
    print("PASS",len(entries),"files, 72 pilot, 3888 main and 1944 policy requests, 128 field decodes")


if __name__ == "__main__":
    main()
