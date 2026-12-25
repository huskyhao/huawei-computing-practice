"""INT8 job throughput under a constant 16-core budget. Inputs are already decoded."""

import argparse
import csv
import json
from multiprocessing import get_context
import os
from pathlib import Path
import time

from common import ROOT, normalize, distance, read, selected, store
from workers_stats import GROUPS, plan


def worker(rank, cpus, ids, commands, replies):
    os.sched_setaffinity(0, cpus)
    from asr import Recognizer, read_wave

    index = read(ROOT / "models/index.json")
    waves = {i: read_wave(ROOT / "models/test" / index[i]["file"]) for i in ids}
    rec = Recognizer("int8", len(cpus))
    check = rec.run(waves[ids[0]])
    replies.put(
        dict(rank=rank, cpus=sorted(os.sched_getaffinity(0)), load_ns=rec.load_ns, text=check["text"])
    )
    while True:
        work = commands.get()
        if work is None:
            break
        seq, i = work
        begin = time.perf_counter_ns()
        result = rec.run(waves[i])
        end = time.perf_counter_ns()
        result.pop("ids")
        replies.put(dict(seq=seq, id=i, rank=rank, begin=begin, end=end, **result))


def run(out, rounds):
    cpus = sorted(os.sched_getaffinity(0))
    if len(cpus) != 16:
        raise ValueError("Run under taskset with exactly 16 CPUs on one NUMA node")
    index = read(ROOT / "models/index.json")
    ids = selected(index)
    ref = {}
    with (ROOT / "measurements/quality/transcripts.jsonl").open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            ref[r["id"]] = r["predictions"]["int8"]["text"]
    assert len(ref) == 945
    out.mkdir(parents=True, exist_ok=False)
    ctx = get_context("spawn")
    pools, workers, ready, groups = {}, [], [], []
    try:
        for n in GROUPS:
            q, result = ctx.Queue(), ctx.Queue()
            pools[n] = q, result
            width = 16 // n
            for rank in range(n):
                part = cpus[rank * width : (rank + 1) * width]
                child = ctx.Process(target=worker, args=(rank, part, ids, q, result))
                child.start()
                workers.append(child)
            for _ in range(n):
                item = result.get(timeout=180)
                assert distance(normalize(item["text"]), normalize(ref[ids[0]])) <= 2
                ready.append(dict(workers=n, **item))
            print(n, "worker(s) ready", flush=True)
        fields = (
            "round",
            "workers",
            "seq",
            "id",
            "rank",
            "begin",
            "end",
            "frames",
            "text",
            "total_ns",
            "pre_ns",
            "ort_ns",
            "ctc_ns",
            "cpu_ns",
        )
        with (out / "jobs.csv").open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            for r, n, batch in plan(ids, rounds):
                q, result = pools[n]
                load = os.getloadavg()[0]
                start = time.perf_counter_ns()
                for pos, i in enumerate(batch):
                    q.put((pos, i))
                results = [result.get(timeout=120) for _ in batch]
                elapsed = time.perf_counter_ns() - start
                for row in results:
                    row["begin"] -= start
                    row["end"] -= start
                    writer.writerow(dict(round=r, workers=n, **row))
                f.flush()
                groups.append(dict(round=r, workers=n, batch_ns=elapsed, load1=load))
                print("round", r, "workers", n, "batch seconds", elapsed / 1e9, flush=True)
    finally:
        for n, (q, result) in pools.items():
            for _ in range(n):
                q.put(None)
        for child in workers:
            child.join(timeout=45)
            if child.is_alive():
                child.terminate()
                child.join()
    assert all(p.exitcode == 0 for p in workers)
    store(
        out / "run.json", dict(rounds=rounds, cpus=cpus, sample_ids=ids, startup=ready, groups=groups)
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("--rounds", type=int, default=5)
    opt = cli.parse_args()
    run(opt.out, opt.rounds)
