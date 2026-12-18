"""Offline audit with independent closed-form sums and within-round ratios."""
import argparse
import csv
import json
import re
import sys
from pathlib import Path
from statistics import median

sys.dont_write_bytecode = True
import order_plan
import plan

ROOT = Path(__file__).resolve().parents[1]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def exact(n, k):
    # Sum over i=0..n-1, j=0..k-1 of (i+1)*(j+3) + 17*(j+1)^2.
    linear = (n*(n+1)//2) * (k*(k+5)//2)
    squared = n * 17 * (k*(k+1)*(2*k+1)//6)
    return linear + squared


def stats(v):
    return {"min": round(min(v), 8), "median": round(median(v), 8),
            "max": round(max(v), 8)}


def ratio(a, b):
    # ns per row for A / ns per row for B equals throughput B / A.
    vals = [x/y for x,y in zip(a,b)]
    return {**stats(vals), "wins": sum(x > 1 for x in vals)}


def instructions(src, order):
    summary = {}
    for build in (["auto"] if order else plan.BUILDS):
        text = (src / (build+".asm")).read_text("ascii")
        blocks = re.split(r"(?m)^[0-9a-f]+ <([a-z0-9_]+)>:\s*$", text)
        functions = dict(zip(blocks[1::2], blocks[2::2]))
        wanted = ({"auto_aos8", "auto_soa8", "auto_soa1"} if order else
                  {f"{build}_{l}{k}" for l in plan.LAYOUTS for k in plan.FIELDS})
        require(set(functions) == wanted, f"assembly symbols {build}")
        for fn, asm in functions.items():
            vector_add = re.findall(r"\buaddw2?\s+v\d+\.2d", asm)
            summary[fn] = len(vector_add)
            if build == "scalar":
                require(not re.search(r"\bv\d+\.\d+[bhsd]", asm), "unexpected SIMD "+fn)
    return summary


def analyze(label):
    require(re.fullmatch(r"[A-Za-z0-9_-]+", label), "invalid label")
    src = ROOT / "measurements" / label
    mode = (src / "mode.txt").read_text("ascii").strip()
    order = (src / "base.txt").exists()
    schedule = list((order_plan if order else plan).batches(mode))
    require((src / "plan.txt").read_text("ascii").splitlines() ==
            [" ".join(map(str,v)) for v in schedule], "wrong plan")
    final_rows = max(v[2] for v in schedule)
    passed = ("PASS lengths=23 scans=4 record_and_flat" if order else
              "PASS lengths=23 kernels=16 independent_element_and_sum_checks")
    require((src / "ubsan.txt").read_text("ascii").strip() == passed, "UBSan")
    check = [passed, f"PASS preflight rows=4096,{final_rows} " +
             ("scans=4" if order else "kernels=16")]
    require((src / "check.txt").read_text("ascii").splitlines() == check, "preflight")
    with (src / "raw.csv").open(encoding="ascii",newline="") as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == len(schedule), "row count")
    counts = dict(minor=0,major=0,voluntary=0,involuntary=0,checked=0)
    times = {}
    for row, spec in zip(rows,schedule):
        if order:
            r,slot,n,l,v,reps = spec
            group = ("record","flat")[v]
            k = 8
        else:
            r,slot,n,b,l,f,reps = spec
            group = plan.BUILDS[b]
            k = plan.FIELDS[f]
        layout = plan.LAYOUTS[l]
        require([int(row[x]) for x in ("round","slot","rows","fields","reps","checked")] ==
                [r,slot,n,k,reps,reps], f"schedule {row}")
        require(row["order" if order else "build"] == group and
                row["layout"] == layout, f"config {row}")
        require(int(row["sum"]) == exact(n,k) < 2**64, f"sum {row}")
        for when in ("before","after"):
            require(int(row["pages_"+when+"_node0"]) == n*32//4096, f"NUMA {row}")
        for key in counts:
            v = int(row[key])
            require(v>=0,key)
            counts[key] += v
        for clock in ("wall","cpu"):
            ns = int(row[clock+"_ns"])
            require(ns>0,clock)
            times.setdefault((n,group,k,layout,clock),[]).append(ns/(n*reps))
    report = dict(batches=len(rows),page_queries=2*len(rows),counters=counts,
                  uaddw_and_uaddw2=instructions(src, order),data={})
    table = ["| 行数 | 组别 | 字段数 | AoS ns/行 | SoA ns/行 | SoA 相对速度 | 轮间范围 | SoA 更快轮数 |",
             "|---:|---|---:|---:|---:|---:|---:|---:|"]
    for n in (4096,final_rows):
        sub = {}
        report["data"][str(n)] = sub
        for group in (("record","flat") if order else plan.BUILDS):
            sub[group] = {}
            for k in ((8,) if order else plan.FIELDS):
                q = {"expected_sum":exact(n,k)}
                sub[group][str(k)] = q
                for clock in ("wall","cpu"):
                    a,s = (times[n,group,k,l,clock] for l in plan.LAYOUTS)
                    q[clock] = {"aos":stats(a),"soa":stats(s),"soa_speedup":ratio(a,s)}
                w = q["wall"]
                x = w["soa_speedup"]
                table.append(f"| {n} | {group} | {k} | {w['aos']['median']:.3f} | "
                             f"{w['soa']['median']:.3f} | {x['median']:.3f} | "
                             f"{x['min']:.3f}–{x['max']:.3f} | {x['wins']} |")
        if order:
            sub["flat_over_record"] = {
                clock: {l:ratio(times[n,"record",8,l,clock],times[n,"flat",8,l,clock])
                        for l in plan.LAYOUTS} for clock in ("wall","cpu")}
    return report, "\n".join(table)+"\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label")
    modes = ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check",action="store_true")
    modes.add_argument("--write",action="store_true")
    args = ap.parse_args()
    for label in ([args.label] if args.label else ["pilot","pilot_order","formal","order"]):
        report,table = analyze(label)
        for name,text in [("summary.json",json.dumps(report,indent=2)+"\n"),("table.md",table)]:
            path = ROOT / "measurements" / label / name
            data = text.encode("utf-8")
            if args.write:
                with path.open("xb") as f:
                    f.write(data)
            else:
                require(path.read_bytes()==data,str(path))
        print(f"PASS {label}: {report['batches']} batches, {report['counters']['checked']} scans, "
              f"{report['page_queries']} all-page queries")


if __name__ == "__main__":
    main()
