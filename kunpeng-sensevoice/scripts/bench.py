"""Repeated, paired measurements with resident sessions and one active request."""

from argparse import ArgumentParser
import csv
import json
import os
from pathlib import Path
import random
import resource
from asr import Recognizer, read_wave
from common import (
    ROOT,
    SEED,
    CONFIGS,
    THREADS,
    selected,
    order,
    read,
    store,
    normalize,
    distance,
    digest,
)


def benchmark(out, quality, pilot=False):
    if not __debug__:
        raise RuntimeError("run without -O")
    cpus = sorted(os.sched_getaffinity(0))
    if len(cpus) < max(THREADS):
        raise RuntimeError("Select at least 16 logical CPUs on one NUMA node")
    items = read(ROOT / "models/index.json")
    sample_ids = selected(items, n=4 if pilot else 16)
    reference = {}
    with (quality / "transcripts.jsonl").open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            reference[r["id"]] = r["predictions"]
    assert len(reference) == read(quality / "run.json")["n"] == len(items)
    waves = {}
    for i in sample_ids:
        path = ROOT / "models/test" / items[i]["file"]
        assert digest(path) == items[i]["sha256"]
        waves[i] = read_wave(path)
    out.mkdir(parents=True, exist_ok=False)
    rounds, warmups = (1, 1) if pilot else (7, 3)
    sessions, loads = {}, []
    init_order = CONFIGS.copy()
    random.Random(SEED + 2).shuffle(init_order)
    for model, threads in init_order:
        engine = Recognizer(model, threads)
        sessions[model, threads] = engine
        loads.append(
            dict(model=model, threads=threads, load_ns=engine.load_ns, session_ns=engine.session_ns)
        )
        gold = reference[sample_ids[0]][model]["text"]
        y = engine.run(waves[sample_ids[0]])
        assert distance(normalize(y["text"]), normalize(gold)) <= max(2, len(gold) // 10)
        print("precheck", model, threads, y["text"], flush=True)
    # This check finishes for every session before any warm-up or timed request.
    fields = (
        "round",
        "id",
        "model",
        "threads",
        "samples",
        "frames",
        "pre_ns",
        "ort_ns",
        "ctc_ns",
        "total_ns",
        "cpu_ns",
        "load1",
        "text",
    )
    nrows = 0
    with (out / "requests.csv").open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for rnd, i, model, threads in order(sample_ids, rounds, warmups):
            assert sorted(os.sched_getaffinity(0)) == cpus
            load = os.getloadavg()[0]
            result = sessions[model, threads].run(waves[i])
            result.pop("ids")
            result.update(
                round=rnd, id=i, model=model, threads=threads, load1=load, samples=len(waves[i])
            )
            writer.writerow(result)
            nrows += 1
            if nrows % 40 == 0:
                f.flush()
                print("done", nrows, "round", rnd, "load", load, flush=True)
    run = dict(
        seed=SEED,
        rounds=rounds,
        warmups=warmups,
        sample_ids=sample_ids,
        nrows=nrows,
        cpus=cpus,
        loads=loads,
        max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    store(out / "run.json", run)
    print("complete", nrows, flush=True)


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("--quality", type=Path, default=ROOT / "measurements/quality")
    cli.add_argument("--pilot", action="store_true")
    opt = cli.parse_args()
    benchmark(opt.out, opt.quality, opt.pilot)
