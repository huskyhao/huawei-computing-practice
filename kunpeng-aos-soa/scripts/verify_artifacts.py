"""Check portable SHA-256 manifest, report structure, tables and actual instructions."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

sys.dont_write_bytecode = True
from analyze import ROOT, analyze, require


def cells(row):
    return [f"{row[method]['median']:.3f}" for method in ("aos","soa","soa_speedup")]


def main():
    entries = set()
    for line in (ROOT / "manifest-sha256.txt").read_text("utf-8").splitlines():
        digest,path = line.split("  ",1)
        p = (ROOT / path).resolve()
        require(ROOT in p.parents and path not in entries, path)
        require(sha256(p.read_bytes()).hexdigest() == digest, path)
        entries.add(path)
    require({"blog.md","assets/aos-soa.png","measurements/formal/raw.csv",
             "measurements/order/raw.csv","src/kernels.c","metadata.json"}<=entries, "manifest")
    article = (ROOT / "blog.md").read_text("utf-8")
    meta = json.loads((ROOT / "metadata.json").read_text("utf-8"))
    require(set(meta) == {"title","category","tags"} and meta["category"] == "鲲鹏" and
            3 <= len(meta["tags"]) <= 6 and article.startswith("# "+meta["title"]+"\n"),"metadata")
    require(re.findall(r"(?m)^## (.+)$",article) ==
            ["一、实验目的","二、实验内容","三、实验结论"], "headings")
    require(re.findall(r"(?m)^### (2\.\d)",article) ==
            [f"2.{i}" for i in range(1,7)], "subheadings")
    require("](assets/aos-soa.png)" in article and
            (ROOT/"assets/aos-soa.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),"figure")
    reports = {}
    for label in ("pilot","pilot_order","formal","order"):
        report,table = analyze(label)
        folder = ROOT / "measurements" / label
        require((folder / "summary.json").read_bytes() ==
                (json.dumps(report, indent=2)+"\n").encode(), label+" summary")
        require((folder / "table.md").read_bytes() == table.encode(), label+" table")
        reports[label] = report
        print("PASS",label,report["batches"],"batches",report["counters"]["checked"],"checked")
    general,control = reports["formal"],reports["order"]
    require({s:n for s,n in general["uaddw_and_uaddw2"].items() if n} ==
            dict(auto_aos2=1,auto_aos4=2,auto_aos8=4,auto_soa1=2),"vector opcodes")
    require(control["uaddw_and_uaddw2"]==dict(auto_aos8=4,auto_soa8=0,auto_soa1=2),"control")
    for n in ["4096","4194304"]:
        for k in ["1","2","4","8"]:
            values = [k]
            for build in ("scalar","auto"):
                values.extend(cells(general["data"][n][build][k]["wall"]))
            require("| "+" | ".join(values)+" |" in article,f"table {n} {k}")
        for mode in ("record","flat"):
            values = cells(control["data"][n][mode]["8"]["wall"])
            require("| "+" | ".join(values)+" |" in article,f"control table {n} {mode}")
    require(sum(r["counters"]["checked"] for r in [general,control])==451000 and
            sum(r["page_queries"] for r in [general,control])==880,"run counts")
    print("PASS",len(entries),"files, metadata, article, tables, assembly, figure")


if __name__ == "__main__":
    main()
