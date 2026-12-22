"""Paired NPU policy test, including model selection in each request."""
import argparse
import csv
import json
from contextlib import ExitStack
from random import Random
from statistics import mean, median
from time import perf_counter_ns as tick

from analyze import load, percentile
from fetch import ROOT, digest, SHA, MODEL
from plan import WIDTHS

POLICIES = ("160", "320", "auto")
ROUNDS, WARMUP, SEED = 9, 12, 69542


def schedule(ids):
    r = Random(SEED)
    for rd in range(ROUNDS):
        for key in r.sample(ids, len(ids)):
            for policy in r.sample(POLICIES, len(POLICIES)):
                yield rd,key,policy


def ref():
    data = load(ROOT/"measurements/formal/validation.json")
    return {(r["id"],r["width"]): r["text"] for r in data["checks"] if r["backend"]=="npu"}


def run(folder, items):
    import onnx
    from PIL import Image
    from bench import recognize
    from device import init_device, OM
    folder.mkdir()
    expected = ref()
    build = load(ROOT/"measurements/build.json")
    assert digest(MODEL) == SHA
    abc = [""] + next(x.value for x in onnx.load(MODEL).metadata_props if x.key=="character").split("\n") + [" "]
    ims = {}
    for key,item in items.items():
        path = ROOT/"corpus"/(key+".png")
        assert digest(path) == item["sha256"]
        with Image.open(path) as im:
            ims[key] = im.convert("RGB")
    keys = list(ims)
    with ExitStack() as stack:
        meta = init_device(stack)
        engines = {}
        for w in WIDTHS:
            assert digest(ROOT/f"models/rec{w}.om") == build["models"][str(w)]["sha256"]
            engines[w] = OM(stack,w)

        def request(k, policy):
            im = ims[k]
            t0 = tick()
            if policy == "auto":
                w = 160 if im.width*48 <= im.height*160 else 320
            else:
                w = int(policy)
            text, _, _, _ = recognize(engines[w],im,w,abc,True)
            elapsed = tick()-t0
            assert text == expected[k,w]
            return w,text,elapsed
        for policy in POLICIES:
            for key in keys:
                request(key,policy)
            for j in range(WARMUP):
                request(keys[j%len(keys)],policy)
        rows = [(r,k,p,*request(k,p)) for r,k,p in schedule(keys)]
    with (folder/"requests.csv").open("x",encoding="utf-8",newline="") as f:
        out = csv.writer(f,lineterminator="\n")
        out.writerow(["round","id","policy","width","text","total_ns"])
        out.writerows(rows)
    meta.update(seed=SEED,rounds=ROUNDS,warmup=WARMUP,requests=len(rows),
                sha256=digest(folder/"requests.csv"), script=digest(ROOT/"scripts/route.py"))
    (folder/"run.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf-8")


def check(folder, items):
    meta = load(folder/"run.json")
    assert meta == dict(soc="Ascend310B1",run_mode=0,seed=SEED,rounds=ROUNDS,warmup=WARMUP,
                       requests=len(items)*ROUNDS*len(POLICIES),sha256=digest(folder/"requests.csv"),
                       script=digest(ROOT/"scripts/route.py"))
    expected = ref()
    with (folder/"requests.csv").open(encoding="utf-8",newline="") as f:
        rows = list(csv.DictReader(f))
    for x,(r,k,p) in zip(rows,schedule(list(items)),strict=True):
        assert (int(x["round"]),x["id"],x["policy"]) == (r,k,p)
        w = 160 if p=="160" or (p=="auto" and items[k]["natural"] <= 160) else 320
        assert int(x["width"]) == w and x["text"] == expected[k,w] and int(x["total_ns"])>0
    stats = {}
    for p in POLICIES:
        sub = [x for x in rows if x["policy"]==p]
        t = [int(x["total_ns"])/1e6 for x in sub]
        stats[p] = dict(n=len(t),mean=mean(t),p50=median(t),p95=percentile(t,.95),
                        exact=sum(x["text"]==items[x["id"]]["text"] for x in sub if x["round"]=="0"),
                        rounds_ms=[sum(int(x["total_ns"]) for x in sub if int(x["round"])==r)/1e6
                                   for r in range(ROUNDS)])
    return stats


def table(s):
    lines = ["| NPU 策略 | 整行正确 | 平均每行（ms） | P95（ms） | 每 72 行平均累计（ms） |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for p,name in zip(POLICIES, ("全用 160", "全用 320", "按宽度选择")):
        a = s[p]
        lines.append(f'| {name} | {a["exact"]}/72 | {a["mean"]:.3f} | {a["p95"]:.3f} | {mean(a["rounds_ms"]):.2f} |')
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--article", action="store_true")
    ap.add_argument("--label",default="route")
    args = ap.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions")
    root = ROOT/"measurements"/args.label
    data = {r["id"]:r for r in load(ROOT/"corpus/index.json")["rows"]}
    if args.run:
        run(root,data)
    result = check(root,data)
    if args.run:
        (root/"summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    assert result == load(root/"summary.json")
    print(table(result))
    if args.article:
        assert table(result) in (ROOT/"blog.md").read_text(encoding="utf-8")
