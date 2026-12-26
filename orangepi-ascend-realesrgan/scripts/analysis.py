"""From raw blocks to timing and fidelity tables. No ML libraries needed."""
import argparse
from collections import defaultdict
import json
from math import log10
from pathlib import Path
from statistics import median, fmean

from plan import PADS, PHOTOS, ROUNDS
from records import BACKENDS, STAGES, ROOT, read_all, load

RESULTS=ROOT/"results"
CASES=("board","photos")


def case(name):
    return "board" if name=="board" else "photos"


def describe(values):
    seq=sorted(values)
    def p(f):
        x=(len(seq)-1)*f
        i=int(x)
        return seq[i]+(x-i)*(seq[min(i+1,len(seq)-1)]-seq[i])
    return dict(median=median(seq),p25=p(.25),p75=p(.75),p95=p(.95),min=seq[0],max=seq[-1])


def fidelity(rows):
    results={}
    for scenario in CASES:
        srows=[r for r in rows if case(r["name"])==scenario]
        base={r["name"]:r for r in srows if r["backend"]=="bicubic"}
        for backend in ("bicubic",*BACKENDS):
            for key in (["full"] if backend=="bicubic" else ["full",*PADS]):
                sample=[r for r in srows if r["backend"]==backend and r["key"]==key]
                assert len(sample)==len(base)==(1 if scenario=="board" else len(PHOTOS))
                res=dict(n=len(sample),
                    psnr_db=fmean(10*log10(255**2*r["count"]/r["sse"]) for r in sample),
                    ssim=fmean(r["ssim"] for r in sample),
                    psnr_better=sum(r["sse"]<base[r["name"]]["sse"] for r in sample),
                    ssim_better=sum(r["ssim"]>base[r["name"]]["ssim"] for r in sample))
                if backend=="npu":
                    res["cross_mae"]=sum(r["cross"]["sum"] for r in sample)/sum(r["count"] for r in sample)
                    res["cross_max"]=max(r["cross"]["maximum"] for r in sample)
                if key!="full":
                    for region in ("seam","other","outside"):
                        cells=[r["zones"][region] for r in sample]
                        res[region+"_mae"]=sum(c["sum"] for c in cells)/sum(c["count"] for c in cells)
                        res[region+"_max"]=max(c["maximum"] for c in cells)
                results[f"{scenario}.{backend}.{key}"]=res
    return results


def performance(blocks):
    resource={}
    reports={}
    for pad in PADS:
        for backend in BACKENDS:
            subset=[b for b in blocks if b["order"]["backend"]==backend and b["order"]["key"]==pad]
            assert len(subset)==ROUNDS
            models=[b["model"] for b in subset]
            resource[f"{backend}.{pad}"]=dict(n=len(subset),
                init_ms=describe(m.get("init_ns",0)/1e6 for m in models),
                load_ms=describe(m["load_ns"]/1e6 for m in models),
                ready_ms=describe(m["ready_ns"]/1e6 for m in models),
                process_peak_mib=describe(b["peak_kib"]/1024 for b in subset))
            for scenario in CASES:
                sample=[r for b in subset for r in b["steps"] if not r["warm"] and case(r["name"])==scenario]
                assert len(sample)==ROUNDS*(3 if scenario=="board" else len(PHOTOS))
                first=sample[0]
                pixels=first["width"]*first["height"]
                assert len({r["input_pixels"] for r in sample})==1
                totals=sum(r["ns"] for r in sample)
                reports[f"{scenario}.{backend}.{pad}"]=dict(n=len(sample),tiles=first["tiles"],
                    input_pixels=first["input_pixels"],factor=first["input_pixels"]/pixels,
                    png_bytes=describe(r["png_bytes"] for r in sample),
                    ms=describe(r["ns"]/1e6 for r in sample),fps=len(sample)*1e9/totals,
                    out_mpix_s=len(sample)*pixels*16*1000/totals,
                    cpu_ms=describe(r["cpu_ns"]/1e6 for r in sample),
                    stage_ms={stage:describe(r[stage]/1e6 for r in sample) for stage in STAGES},
                    share={stage:100*sum(r[stage] for r in sample)/totals for stage in STAGES})
    speed={}
    for scenario in CASES:
        for pad in PADS:
            groups=defaultdict(dict)
            for b in blocks:
                spec=b["order"]
                if spec["key"]!=pad:
                    continue
                key=(spec["round"],spec["slot"])
                groups[key][spec["backend"]]=[r for r in b["steps"] if case(r["name"])==scenario and not r["warm"]]
            pairs=[]
            for row in groups.values():
                for cpu,npu in zip(row["cpu"],row["npu"],strict=True):
                    assert cpu["name"]==npu["name"] and cpu["index"]==npu["index"]
                    pairs.append(cpu["ns"]/npu["ns"])
            cpu,npu=[reports[f"{scenario}.{b}.{pad}"] for b in BACKENDS]
            assert len(pairs)==cpu["n"]==npu["n"]
            speed[f"{scenario}.{pad}"]=dict(ratio_of_medians=cpu["ms"]["median"]/npu["ms"]["median"],
                                           paired=describe(pairs),npu_faster=sum(v>1 for v in pairs))
    return resource,reports,speed


def counts(blocks,status):
    return dict(blocks=len(blocks),warmed=sum(r["warm"] for b in blocks for r in b["steps"]),
        samples=sum(not r["warm"] for b in blocks for r in b["steps"]),
        calls={k:sum(b["calls"] for b in blocks if b["order"]["backend"]==k) for k in BACKENDS},
        temp_c=describe(s["temp_c"] for s in status),min_available_kib=min(s["available_kib"] for s in status),
        min_log_free=min(s["log_free"] for s in status),codes=sorted({c for s in status for c in s["health"]}))


def report():
    runs,quality,outputs=read_all()
    resource,timing,speed=performance(runs["formal"][0])
    return dict(counts={k:counts(*r) for k,r in runs.items()},
                atc_seconds={k:load(k+".json")["ns"]/1e9 for k in
                             [f"x4_{128+2*p}x{128+2*p}" for p in PADS]+["x4_192x256","x4_240x320"]},
                quality=fidelity(quality),resource=resource,timing=timing,speedup=speed,
                distinct_outputs=len(outputs))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    data=report()
    if args.out:
        args.out.mkdir(parents=True,exist_ok=True)
        with (args.out/"summary.json").open("x",encoding="utf8",newline="\n") as f:
            print(json.dumps(data,indent=2,allow_nan=False),file=f)
    else:
        assert data==json.loads((RESULTS/"summary.json").read_text("utf8"))
    print("PASS",data["counts"]["formal"])
