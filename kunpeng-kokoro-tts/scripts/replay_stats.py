"""Inspect separate ONNX Runtime traces. Only public, anonymous fields are read."""
import argparse
from collections import Counter
import csv
import hashlib
import itertools
import json
from pathlib import Path
from statistics import mean
import wave

from analyze import require, read_json
from plan import TEXT, SID, SR, SPEED, normalize, distance


def compute(folder, full_audio=False):
    inputs = read_json(folder/"input.json")
    require(inputs["text"] == TEXT["short"] and inputs["sid"] == SID
            and inputs["speed"] == SPEED, "input")
    chunks = inputs["tokens"]
    require([len(s) for s in chunks] == [23, 17]
            and all(s[0] == s[-1] == 0 for s in chunks), "slots/boundary symbols")
    replay = read_json(folder/"replay.json")
    runs = replay["runs"]
    require(len(runs)==6 and replay["ort"]=="1.27.0", "replay count/runtime")
    by_name = {r["file"]: r for r in read_json(folder/"asr.json")}
    totals = {}
    outputs = {}
    ref = normalize(TEXT["short"])
    for run in runs:
        n, r = run["threads"], run["round"]
        name = f"r{r:02d}-{n}-short.wav"
        require(run["frames"]==inputs["untrimmed_frames"] and run["ns"]>0, name)
        totals[n,r] = run["ns"]
        hyp = by_name[name]
        require(hyp["edits"] == distance(ref, normalize(hyp["hypothesis"]))
                and hyp["chars"] == len(ref) and hyp["edits"] <= 3, name)
        if full_audio:
            require(hyp["digest"] == hashlib.sha256((folder/name).read_bytes()).hexdigest(), name)
            with wave.open(str(folder/name), "rb") as src:
                require((src.getframerate(),src.getnframes()) == (SR,run["frames"]), name)
    require(set(totals) == set(itertools.product([1,8],range(3))), "replay plan")
    counts = Counter()
    durations = {1:Counter(),8:Counter()}
    with (folder/"kernels.csv").open(encoding="utf-8", newline="") as file:
        for item in csv.DictReader(file):
            n,r,k,us = [int(item[f]) for f in ("threads","round","chunk","duration_us")]
            require(us>=0 and (n,r) in totals and 0<=k<len(chunks)
                    and item["provider"]=="CPUExecutionProvider", "event")
            counts[n,r,k] += 1
            if r:
                durations[n][item["op"]] += us
    require(len(counts)==12 and min(counts.values())>0,"missing profile window")
    for n in [1,8]:
        c = durations[n]
        outputs[str(n)] = dict(mean_s=mean(totals[n,r] for r in [1,2])/1e9,
                              event_count=sum(counts[n,r,k] for r in [1,2] for k in [0,1]),
                              event_us=sum(c.values()),
                              op_us=dict(c.most_common()))
    return outputs


def main():
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path, nargs="?", default=Path("measurements/replay"))
    p.add_argument("--full-audio", action="store_true")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    result = compute(args.directory,args.full_audio)
    path = args.directory / "summary.json"
    if args.write:
        with path.open("x",encoding="utf-8") as out:
            json.dump(result,out,indent=2)
    else:
        require(read_json(path)==result,"profile summary")
    for n,d in result.items():
        print(n,"thread(s)", round(d["mean_s"],3),"s",d["event_count"],"events")
        for op, us in list(d["op_us"].items())[:6]:
            print(f"{op:30s} {us/2e6:8.4f} s   {100*us/d['event_us']:6.2f}%")


if __name__ == "__main__":
    main()
