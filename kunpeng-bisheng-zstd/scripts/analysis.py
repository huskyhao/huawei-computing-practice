"""Descriptive statistics. All compiler comparisons use GCC as the denominator."""
import argparse
from collections import defaultdict
from math import sqrt
import json
from pathlib import Path
from statistics import median, quantiles

from config import TOOLS
from records import read_all, ROOT, load, traces, api_records, window_records, schedules, mixes, UNIT

RESULTS=ROOT/"results"


def describe(values):
    values=list(values)
    low,mid,high=quantiles(values,n=4,method="inclusive")
    return dict(median=median(values),p25=low,p75=high,minimum=min(values),maximum=max(values))


def delta(gcc,bs,smaller):
    return ((gcc-bs) if smaller else (bs-gcc))*100/gcc


def change(base,variant,smaller=False):
    differences=[delta(g,b,smaller) for g,b in zip(base,variant,strict=True)]
    return dict(percent=delta(median(base),median(variant),smaller),
                paired_percent=describe(differences),positive=sum(d>0 for d in differences),
                ties=sum(d==0 for d in differences),n=len(differences))


def index(r,kind):
    if kind=="build":
        return f"O{r['opt']}.j{r['jobs']}"
    flag=("on" if r["async_io"] else "off") if kind=="io" else r.get("path","pmu")
    return ".".join(map(str,(r["corpus"],flag,"O"+str(r["opt"]),r["action"],r["workers"])))


def metrics(r,kind):
    result=dict(rss_mib=r["rss_kib"]/1024,load1=r["load1"],major=r["major"],
                inblock=r["inblock"],oublock=r["oublock"],nvcsw=r["nvcsw"],nivcsw=r["nivcsw"])
    if kind=="build":
        result.update(seconds=r["wall_ns"]/1e9,cpu_s=r["cpu_ns"]/1e9,
                      cli_bytes=r["cli_bytes"],text_bytes=r["text_bytes"],archive_bytes=r["archive_bytes"])
    elif kind in ("pmu","dispatch"):
        p=r["events"]
        scale=p["enabled_ns"]/p["running_ns"]
        result.update(cycles_per_byte=p["cycles"]*scale/r["bytes"],
                      instructions_per_byte=p["instructions"]*scale/r["bytes"],
                      ipc=p["instructions"]/p["cycles"],running_fraction=1/scale)
        if "branch_misses" in p:
            result.update(misses_per_kib=p["branch_misses"]*scale*1024/r["bytes"])
        if "branches" in p:
            result.update(branches_per_kib=p["branches"]*scale*1024/r["bytes"])
        if kind=="dispatch":
            result.update(r["blocks"],calls=r["calls"])
    else:
        elapsed=r["wall_ns"] if kind=="io" else r["ns"]
        cpu=r["cpu_ns"] if kind=="io" else r["inner_cpu_ns"]
        result.update(ms=elapsed/1e6,cpu_ms=cpu/1e6,util_cores=cpu/elapsed,
                      threads=r["threads"],mib_s=r["bytes"]*1e9/elapsed/2**20,
                      compressed=r["compressed"],ratio=r["bytes"]/r["compressed"])
    return result


def series(rows,kind):
    groups=defaultdict(lambda: defaultdict(dict))
    for r in rows:
        group=groups[index(r,kind)][r["tool"]]
        assert r["round"] not in group
        group[r["round"]]=metrics(r,kind)
    result={}
    for key,pair in sorted(groups.items()):
        assert set(pair)==set(TOOLS)
        n=len(pair["gcc"])
        assert all(set(d)==set(range(n)) for d in pair.values())
        out=dict(n=n,change={})
        fields=set(pair["gcc"][0])
        assert all(set(m)==fields for group in pair.values() for m in group.values())
        samples={t:{f:[pair[t][i][f] for i in range(n)] for f in sorted(fields)} for t in TOOLS}
        for t in TOOLS:
            out[t]={f:describe(seq) for f,seq in samples[t].items()}
        for field in ("seconds","cpu_s","ms","cpu_ms","mib_s","rss_mib","text_bytes","cli_bytes",
                      "cycles_per_byte","instructions_per_byte","misses_per_kib"):
            if field in fields:
                gcc,bs=[samples[t][field] for t in TOOLS]
                if min(gcc)>0:
                    out["change"][field]=change(gcc,bs,smaller=field!="mib_s")
        result[key]=out
    if kind in ("runtime","api"):
        for key,cell in result.items():
            base=result[key.rsplit(".",1)[0]+".0"]
            for tool in TOOLS:
                cell[tool]["speedup"]=cell[tool]["mib_s"]["median"]/base[tool]["mib_s"]["median"]
    return result


def io_effect(rows):
    groups=defaultdict(lambda: defaultdict(dict))
    for r in rows:
        key=index(r,"io").replace(".on.",".").replace(".off.",".")+"."+r["tool"]
        groups[key][r["async_io"]][r["round"]]=metrics(r,"io")["mib_s"]
    return {k:change([g[True][i] for i in range(len(g[True]))],
                     [g[False][i] for i in range(len(g[True]))]) for k,g in sorted(groups.items())}


def diagnostics(rows):
    info=defaultdict(list)
    for r in rows:
        objects=r["objects"]
        last,second=sorted(objects,key=lambda o:objects[o]["end"],reverse=True)[:2]
        end=objects[last]["end"]
        alone=end-max(objects[last]["start"],objects[second]["end"])
        times={k:v["end"]-v["start"] for k,v in objects.items()}
        info[r["tool"]+str(r["opt"])].append(dict(last=last,span_s=end/1e9,alone_s=alone/1e9,
            occupied=sum(times.values())/end,units={k:t/1e9 for k,t in times.items()}))
    result={}
    for key,values in sorted(info.items()):
        record={field:describe(p[field] for p in values) for field in ("span_s","alone_s","occupied")}
        record["last"]=[p["last"] for p in values]
        record["object_seconds"]={k:median(p["units"][k] for p in values) for k in sorted(values[0]["units"])}
        result[key]=record
    return result


def scheduling(rows):
    result={}
    for t in TOOLS:
        pair=[]
        for first in (False,True):
            group=sorted([r for r in rows if r["first"]==first and r["tool"]==t],key=lambda r:r["round"])
            assert [r["round"] for r in group]==list(range(5))
            pair.append(group)
        original,early=pair
        times=[[r["wall_ns"]/1e9 for r in group] for group in pair]
        starts=[[r["objects"][UNIT]["start"]/1e9 for r in group] for group in pair]
        result[t]=dict(default=describe(times[0]),early=describe(times[1]),change=change(*times,smaller=True),
                       original_start=describe(starts[0]),early_start=describe(starts[1]),
                       last=[max(r["objects"],key=lambda k:r["objects"][k]["end"]) for r in early])
    return result


def sequence_effect(main, followup):
    from sequence import CASES, N
    result={}
    for corpus,path,n in CASES:
        def select(rows):
            return [r for r in rows if (r["corpus"],r["path"],r["workers"])==(corpus,path,n)
                    and r["opt"]==3 and r["action"]=="compress" and not r["warm"]]
        def split(rows):
            ratios={t:[] for t in TOOLS}
            for a,b in zip(rows[::2],rows[1::2],strict=True):
                assert a["round"]==b["round"] and a["slot"]==b["slot"] and a["tool"]!=b["tool"]
                ns={r["tool"]:r["ns"] for r in (a,b)}
                ratios[a["tool"]].append(100*(ns["gcc"]/ns["bs"]-1))
            return {t:dict(n=len(q),median=median(q)) for t,q in ratios.items()}
        old,new=select(main),select(followup)
        assert len(old)==22 and len(new)==4*N
        diffs=[]
        for i in range(N):
            group=new[4*i:4*i+4]
            assert [r["round"] for r in group]==[i]*4
            assert [r["tool"] for r in group] in (["gcc","bs","bs","gcc"],["bs","gcc","gcc","bs"])
            gcc,bs=([r["ns"] for r in group if r["tool"]==t] for t in TOOLS)
            diffs.append(100*(sqrt(gcc[0]*gcc[1]/(bs[0]*bs[1]))-1))
        balanced=split(new)
        assert all(s["n"]==N for s in balanced.values())
        result[f"{corpus}.{path}.{n}"]=dict(primary_first=split(old),repeat_first=balanced,
            groups=diffs,percent=describe(diffs),positive=sum(x>0 for x in diffs),
            mib_s={t:describe(r["bytes"]*1e9/(2**20*r["ns"]) for r in new if r["tool"]==t) for t in TOOLS})
    return result


def report():
    builds,runtime,io,pmu,profiles=read_all()
    data=dict(corpus=load("corpus"),build=series(builds,"build"),runtime=series(runtime,"runtime"),
              io=series(io,"io"),io_off_vs_on=io_effect(io),pmu=series(pmu,"pmu"),hotspots={})
    for key,r in sorted(profiles.items()):
        f=r["functions"][0]
        data["hotspots"][".".join(key)]=dict(symbol=f["symbol"],size=f["size"],total=r["samples"],
            unmapped=r["unmapped"],count=f["count"],share_percent=100*f["count"]/r["samples"],
            top=f["top"][0])
    data["counts"]={k:len(v) for k,v in zip(("build","runtime","io","pmu","profiles"),
                                             (builds,runtime,io,pmu,profiles))}
    trace=traces()
    data["trace"]=diagnostics(trace)
    data["counts"]["trace"]=len(trace)
    api=api_records()
    data["api"]=series(api,"api")
    data["counts"]["api"]=len(api)
    for kind,rows in window_records().items():
        data[kind]=series(rows,kind)
        data["counts"][kind]=len(rows)
    ordered=schedules()
    data["schedule"]=scheduling(ordered)
    data["counts"]["schedule"]=len(ordered)
    mix=mixes()
    data["mix"]=series(mix,"mix")
    data["counts"]["mix"]=len(mix)
    from sequence import verified
    repeated=verified()
    data["sequence"]=sequence_effect(runtime,repeated)
    data["counts"]["sequence"]=len(repeated)
    data["load1"]={k:describe(r["load1"] for r in v) for k,v in
                   (("build",builds),("runtime",runtime),("io",io),("pmu",pmu))}
    return data


def write(data,dest):
    dest.mkdir(parents=True,exist_ok=True)
    with (dest/"summary.json").open("x",encoding="utf8",newline="\n") as f:
        print(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),file=f)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,help="new result directory; otherwise verify the saved summary")
    args=parser.parse_args()
    result=report()
    if args.out:
        write(result,args.out)
    else:
        assert result==json.loads((RESULTS/"summary.json").read_text("utf8"))
    print("PASS",result["counts"])
