"""Validate raw paths, CTC strings and timings, then reproduce all result tables."""
import argparse
import csv
import json
import math
from statistics import mean, median

from fetch import ROOT, SHA, digest
from plan import BACKENDS, FIELDS, MODES, SEED, STAGES, WIDTHS, edits, schedule


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def percentile(values, q):
    v = sorted(values)
    pos = (len(v)-1)*q
    j = int(pos)
    return v[j] + (v[math.ceil(pos)]-v[j])*(pos-j)


def summarize(label, full=False):
    folder = ROOT / "measurements" / label
    run = load(folder/"run.json")
    for name, path in [("csv", folder/"requests.csv"), ("validation", folder/"validation.json"),
                       ("index", ROOT/"corpus/index.json"), ("build", ROOT/"measurements/build.json")]:
        assert digest(path) == run[name+"_sha256"], path
    build = load(ROOT/"measurements/build.json")
    assert build["onnx_sha256"] == SHA and build["dictionary"] == 6623
    assert run["soc"] == "Ascend310B1" and run["run_mode"] == 0 and run["seed"] == SEED
    assert set(run["scripts"]) == {"bench.py", "device.py", "plan.py"}
    for name, sha in run["scripts"].items():
        assert digest(ROOT/"scripts"/name) == sha, name
    for w in WIDTHS:
        shape = run["descriptors"][str(w)]
        assert shape == dict(input=[1,3,48,w], output=[1,w//8,6625],
                             in_bytes=w*48*3*4, out_bytes=w//8*6625*4)
    index = load(ROOT/"corpus/index.json")["rows"]
    assert len(index) == len({r["id"] for r in index}) == 72
    for item in index:
        assert digest(ROOT/"corpus"/(item["id"]+".png")) == item["sha256"]
        assert item["natural"] == math.ceil(item["width"]*48/item["height"])
    if run["args"]["pilot"]:
        index = [index[j] for j in (0,4,29,36,55,65)]
    truth = {item["id"]:item["text"] for item in index}
    groups = {item["id"]:"short" if item["natural"] <= 160 else "long" for item in index}
    valid = load(folder/"validation.json")
    tests, used = valid["checks"], valid["used"]
    scores = None
    if full:
        import numpy as np
        scores = np.load(folder/"scores.npz", allow_pickle=False)
        assert len(scores.files) == len(tests)
    pred = {}
    for check in tests:
        i,b,w = (check[k] for k in ("id","backend","width"))
        seq = check["path"]
        assert len(seq) == w//8 and all(0 <= c < 6625 for c in seq)
        # Independently reconstruct greedy CTC text by run lengths.
        from itertools import groupby
        text = "".join(used[str(t)] for t,_ in groupby(seq) if t != 0)
        assert text == check["text"] and edits(truth[i],text) == check["edits"]
        assert 0 <= check["max_sum_error"] < .01 and 0 <= check["mae"] <= check["max_diff"]
        assert (i,b,w) not in pred
        pred[i,b,w] = check
        if scores is not None:
            y = scores[f"{b}_{w}_{i}"]
            assert y.dtype == np.float32 and y.shape == (1,w//8,6625) and np.isfinite(y).all()
            assert y.min() >= -0.001 and y.max() <= 1.001
            assert y[0].argmax(axis=1).tolist() == seq
            diff = np.abs(y - scores[f"cpu1_{w}_{i}"])
            assert float(diff.max()) == check["max_diff"]
            assert math.isclose(float(diff.mean()), check["mae"], rel_tol=1e-5)
            assert abs(float(np.abs(y.sum(axis=2)-1).max()) - check["max_sum_error"]) < 2e-6
    if scores is not None:
        scores.close()
    assert set(pred) == {(i,b,w) for i in truth for b,w in MODES}
    with (folder/"requests.csv").open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert tuple(reader.fieldnames) == FIELDS
        rows = list(reader)
    expected = schedule(list(truth), run["args"]["rounds"])
    by_mode = {(b,w):[] for b,w in MODES}
    for row, (r,i,s,b,w) in zip(rows, expected, strict=True):
        assert (int(row["round"]),row["id"],int(row["slot"]),row["backend"],int(row["width"])) == (r,i,s,b,w)
        assert row["text"] == pred[i,b,w]["text"]
        ns = {k:int(row[k]) for k in STAGES + ("total",)}
        assert sum(ns[k] for k in STAGES) == ns["total"]
        for k in STAGES:
            if b != "npu" and k in ("write","read"):
                assert ns[k] == 0
            else:
                assert ns[k] > 0
        by_mode[b,w].append((r,i,ns))
    result = dict(requests=len(rows), measurements={}, widths={}, groups={}, startup_ms={})
    for k, v in run["loads_ns"].items():
        result["startup_ms"][k] = v/1e6
    for b,w in MODES:
        samples = by_mode[b,w]
        totals = [t["total"]/1e6 for _,_,t in samples]
        c = [pred[i,b,w] for i in truth]
        exact = sum(t["edits"] == 0 for t in c)
        nedit = sum(t["edits"] for t in c)
        length = sum(map(len,truth.values()))
        stages = {k:mean(t[k] for _,_,t in samples)/1e6 for k in STAGES}
        agree = sum(t["text"] == pred[t["id"],"cpu1",w]["text"] for t in c)
        assert exact >= len(truth)*.45 and (b != "npu" or agree >= len(truth)*.85)
        result["measurements"][f"{b}_{w}"] = dict(n=len(samples), exact=exact, total=len(c),
            accuracy=100*exact/len(c), errors=nedit, length=length, cer=100*nedit/length,
            agree=agree, max_diff=max(t["max_diff"] for t in c), mean_mae=mean(t["mae"] for t in c),
            p50=median(totals), p95=percentile(totals,.95), avg=mean(totals),
            run_p50=median(t["execute"] for _,_,t in samples)/1e6, stages=stages,
            round_p50=[median(t["total"]/1e6 for j,_,t in samples if j == rd)
                       for rd in range(run["args"]["rounds"])])
        if b == "npu":
            for group in ("short","long"):
                ids = [i for i in truth if groups[i] == group]
                result["groups"][f"{group}_{w}"] = dict(n=len(ids),
                    exact=sum(pred[i,b,w]["edits"] == 0 for i in ids),
                    errors=sum(pred[i,b,w]["edits"] for i in ids),
                    p50=median(t["total"] for _,i,t in samples if i in ids)/1e6)
    m = result["measurements"]
    for w in WIDTHS:
        cpu, npu = m[f"cpu3_{w}"], m[f"npu_{w}"]
        result["widths"][str(w)] = dict(speedup=cpu["p50"]/npu["p50"],
            faster_rounds=sum(a>b for a,b in zip(cpu["round_p50"], npu["round_p50"])))
    return result


def tables(s):
    m, g = s["measurements"], s["groups"]
    lines = ["| 输入宽度 | 执行路径 | 整行正确 | CER | 执行 P50（ms） | 端到端 P50（ms） | 端到端 P95（ms） |",
             "| ---: | --- | ---: | ---: | ---: | ---: | ---: |"]
    for w in WIDTHS:
        for b, name in zip(BACKENDS, ("CPU 1 线程","CPU 3 线程","NPU")):
            z = m[f"{b}_{w}"]
            lines.append(f'| {w} | {name} | {z["exact"]}/{z["total"]} | {z["cer"]:.2f}% | '
                         f'{z["run_p50"]:.3f} | {z["p50"]:.3f} | {z["p95"]:.3f} |')
    group = ["| 文本行 | 宽 160 整行正确 | 宽 320 整行正确 | 宽 160 P50（ms） | 宽 320 P50（ms） |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for key,name in (("short","短行"),("long","长行")):
        x,y = g[key+"_160"],g[key+"_320"]
        group.append(f'| {name} | {x["exact"]}/{x["n"]} | {y["exact"]}/{y["n"]} | '
                     f'{x["p50"]:.3f} | {y["p50"]:.3f} |')
    return ["\n".join(t) for t in (lines,group)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("labels", nargs="*", default=["pilot","formal"])
    ap.add_argument("--scores", action="store_true", help="also verify local-only probability arrays")
    ap.add_argument("--write", action="store_true", help="create summaries once for a new run")
    ap.add_argument("--article", action="store_true", help="also match the two tables in blog.md")
    args = ap.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions")
    for name in args.labels:
        s = summarize(name, args.scores)
        path = ROOT/"measurements"/name/"summary.json"
        raw = (json.dumps(s, ensure_ascii=False, indent=2)+"\n").encode("utf-8")
        if args.write:
            with path.open("xb") as out:
                out.write(raw)
        else:
            assert json.loads(raw) == load(path)
        print(name, "PASS", s["requests"], "timed lines")
        if name == "formal":
            for table in tables(s):
                print(table)
                if args.article:
                    assert table in (ROOT/"blog.md").read_text(encoding="utf-8")
