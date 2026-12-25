"""Do workers wait for stragglers? Compare two orders within each resident pool."""

from argparse import ArgumentParser
import csv
from multiprocessing import get_context
import os
from pathlib import Path
from time import perf_counter_ns

from common import ROOT, SEED, distance, normalize, read, selected, store
from score import items
from dispatch_stats import ROUNDS, WIDTHS, plan
from workers import worker


def benchmark(folder):
    cpus = sorted(os.sched_getaffinity(0))
    if len(cpus) != 16:
        raise ValueError("choose 16 CPUs on the same node")
    records = sorted(items(ROOT / "measurements/quality"), key=lambda v: v["id"])
    ids = selected(records)
    index = read(ROOT / "models/index.json")
    assert all(index[i]["sha256"] == records[i]["sha256"] for i in ids)
    ref = normalize(records[ids[0]]["predictions"]["int8"]["text"])
    folder.mkdir(parents=True, exist_ok=False)
    ctx = get_context("spawn")
    pools, children, ready, groups = {}, [], [], []
    try:
        for n in WIDTHS:
            q, replies = ctx.Queue(), ctx.Queue()
            pools[n] = (q, replies)
            width = 16 // n
            for rank in range(n):
                cpuset = cpus[rank * width : (rank + 1) * width]
                child = ctx.Process(target=worker, args=(rank, cpuset, ids, q, replies))
                child.start()
                children.append(child)
            for _ in range(n):
                item = replies.get(timeout=200)
                assert distance(normalize(item["text"]), ref) <= 2
                ready.append(dict(workers=n, **item))
            print(n, "workers ready", flush=True)
        fields = "round workers policy seq id rank begin end frames text total_ns pre_ns ort_ns ctc_ns cpu_ns".split()
        with (folder / "jobs.csv").open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            for r, n, policy, batch in plan(records):
                q, replies = pools[n]
                load = os.getloadavg()[0]
                start = perf_counter_ns()
                for pos, i in enumerate(batch):
                    q.put((pos, i))
                received = [replies.get(timeout=120) for _ in batch]
                elapsed = perf_counter_ns() - start
                for row in received:
                    row["begin"] -= start
                    row["end"] -= start
                    writer.writerow(dict(round=r, workers=n, policy=policy, **row))
                f.flush()
                groups.append(dict(round=r, workers=n, policy=policy, load1=load, batch_ns=elapsed))
                print(r, n, policy, elapsed / 1e9, flush=True)
    finally:
        for n, (q, _) in pools.items():
            for _ in range(n):
                q.put(None)
        for child in children:
            child.join(timeout=60)
            if child.is_alive():
                child.terminate()
                child.join()
    assert all(p.exitcode == 0 for p in children)
    store(
        folder / "run.json",
        dict(cpus=cpus, ids=ids, seed=SEED + 6, rounds=ROUNDS, startup=ready, groups=groups),
    )


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("out", type=Path)
    benchmark(cli.parse_args().out)
