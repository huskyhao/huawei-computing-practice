"""Validate sampling, timing partitions and run fingerprints, then summarize in us."""
import argparse
import csv
import json
from itertools import zip_longest
from statistics import median

from plan import (ROOT, INPUT_SEED, ORDER_SEED, WEIGHT_SEED, METHODS, MODEL_DIMS,
                  BATCH, FIELDS, POOL, digest, schedule)

DATA = ROOT / "measurements"
LABELS = ["pilot", "formal", "control"]


def check(ok, what):
    if not ok:
        raise ValueError(what)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def metrics(values):
    a = sorted(values)
    def percentile(p):
        idx, part = divmod((len(a)-1)*p, 100)
        return (a[idx]*(100-part) + a[min(idx+1, len(a)-1)]*part)/100000
    return {"mean_us":round(sum(a)/(len(a)*1000), 6),
            "p50_us":percentile(50), "p95_us":percentile(95),
            "p99_us":percentile(99), "max_us":max(a)/1000}


def verify_meta(label, d):
    meta = read_json(d/"run.json")
    check(meta["label"] == label and meta["pool"] == POOL, "label/pool")
    check(meta["input_seed"] == INPUT_SEED and meta["order_seed"] == ORDER_SEED, "seeds")
    check(meta["requests_sha256"] == digest(d/"requests.csv"), "requests digest")
    check(meta["build_sha256"] == digest(DATA/"build.json"), "build digest")
    for key in ["plan.py", "benchmark.py"]:
        check(meta["scripts"][key] == digest(ROOT/"scripts"/key), key)
    build = read_json(DATA/"build.json")
    check(build["seed"] == WEIGHT_SEED and build["build_script"] == digest(ROOT/"scripts/build.py"), "build")
    check(meta["soc"] == build["soc"] == "Ascend310B1" and meta["run_mode"] == 0, "platform")
    for key, dims in MODEL_DIMS.items():
        item = build["models"][key]
        check(item["returncode"] == 0 and item["reference_elements"] == BATCH*dims[1], "ATC/reference")
        for suffix in ("om","onnx"):
            file = ROOT/"models"/(key+"."+suffix)
            if file.exists():
                check(digest(file) == item[suffix+"_sha256"], file)
        for direction, width in zip(["input","output"], dims):
            desc = meta["descriptors"][key][direction]
            check(desc == dict(shape=[BATCH,width], bytes=BATCH*width*4, dtype=0, format=2), desc)
    check(meta["buffers"] == dict(shared_address=True, separate_address=True, distinct_descriptors=True),
          "buffer identity checks")
    valid = meta["validation"]
    for name in ("final", "intermediate"):
        modes = METHODS if name == "final" else METHODS[:-1]
        hashes = {valid[m][name+"_sha256"] for m in modes}
        check(len(hashes)==1 and len(hashes.pop()) == 64, name)
    return meta


def summarize(label):
    d = DATA/label
    meta = verify_meta(label, d)
    rd, reps, outer = meta["rounds"], meta["repeats"], meta["outer_only"]
    times = {m:{f:[] for f in FIELDS[5:]} for m in METHODS}
    with (d/"requests.csv").open(newline="") as handle:
        rows = csv.reader(handle)
        check(tuple(next(rows)) == FIELDS, "header")
        for k,(spec,row) in enumerate(zip_longest(schedule(rd,reps), rows),1):
            check(row is not None and spec is not None and len(row)==len(FIELDS), ("count",k))
            check(list(map(str,spec))==row[:5], ("schedule",k))
            m = spec[-1]
            total = int(row[-1])
            check(total>0, ("total",k))
            times[m]["total_ns"].append(total)
            if outer:
                check(row[5:-1] == [""]*6, ("outer-only",k))
                continue
            stages = list(map(int,row[5:-1]))
            check(min(stages)>=0 and sum(stages)==total, ("partition",k))
            positive = [x>0 for x in stages]
            check(positive == ([True,False,False,False,True,True] if m=="merged"
                               else [True,True,True,True,False,True]), ("path",k))
            for f,n in zip(FIELDS[5:-1], stages):
                times[m][f].append(n)
    check(meta["verified_requests"]==rd*reps*len(METHODS), "validation count")
    out = dict(requests=meta["verified_requests"], per_method=rd*reps, executes=rd*reps*7,
               rounds=rd, repeats=reps, warmup=meta["warmup"], outer_only=outer, methods={}, comparisons={})
    for m, columns in times.items():
        stats = {k[:-3]:metrics(a) for k,a in columns.items() if a}
        t = columns["total_ns"]
        stats["round_p50_us"] = [median(t[i:i+reps])/1000 for i in range(0,len(t),reps)]
        out["methods"][m] = stats
    for i,m in enumerate(METHODS):
        for n in METHODS[i+1:]:
            a,b = (out["methods"][j] for j in (m,n))
            x,y = a["total"]["p50_us"], b["total"]["p50_us"]
            wins = sum(v < u for u,v in zip(a["round_p50_us"], b["round_p50_us"]))
            out["comparisons"][m+"_to_"+n] = dict(p50_drop_us=round(x-y,6),
                p50_drop_pct=round(100*(x-y)/x,6), rounds_lower=wins)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--labels", nargs="+", default=LABELS)
    p.add_argument("--check", action="store_true", help="compare to the saved summary")
    args = p.parse_args()
    for label in args.labels:
        out = summarize(label)
        path = DATA/label/"summary.json"
        if args.check:
            check(read_json(path)==out, path)
        else:
            with path.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(out,f,indent=2)
                f.write("\n")
        print(label, out["requests"], "requests", out["executes"], "synchronous executes")
        for name,stats in out["methods"].items():
            print(name,stats["total"],"handoff",stats.get("handoff",{}).get("p50_us"))
        print(out["comparisons"])


if __name__ == "__main__":
    main()
