"""Run an ordered job list on disjoint CPU sets, with one persistent ASR session per process."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from multiprocessing import get_context
import os
from pathlib import Path
import sys
from time import perf_counter_ns

from common import MODELS, RATE


def init_worker(assignments, model):
    global asr, reader
    mask = assignments.get(timeout=20)
    os.sched_setaffinity(0, mask)
    if sorted(os.sched_getaffinity(0)) != mask:
        raise RuntimeError("could not apply CPU assignment")
    from asr import Recognizer, read_wave

    asr = Recognizer(model, len(mask))
    reader = read_wave


def transcribe(path):
    try:
        x = reader(path)
        result = asr.run(x)
        return dict(
            file=path.name,
            samples=len(x),
            rate=RATE,
            text=result["text"],
            latency_ms=result["total_ns"] / 1e6,
            cpus=sorted(os.sched_getaffinity(0)),
        )
    except Exception as e:
        return dict(file=path.name, error=str(e))


def frame_count(path):
    # All accepted files have the same sample rate, so length in frames suffices.
    import soundfile as sf

    try:
        return sf.info(path).frames
    except (OSError, RuntimeError):
        return 0  # Let the regular reader report this file's error in input order.


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("inputs", type=Path, nargs="+", help="16 kHz mono WAV files")
    cli.add_argument("--workers", type=int, default=2)
    cli.add_argument("--threads", type=int, default=4, help="threads per process")
    cli.add_argument("--model", choices=MODELS, default="int8")
    cli.add_argument(
        "--longest-first",
        action="store_true",
        help="inspect WAV headers and schedule longer files first",
    )
    args = cli.parse_args()
    allowed = sorted(os.sched_getaffinity(0))
    if min(args.workers, args.threads) < 1 or args.workers * args.threads > len(allowed):
        cli.error("choose positive counts with workers * threads <= currently allowed CPUs")
    n = min(args.workers, len(args.inputs))
    ctx = get_context("spawn")
    places = ctx.Queue()
    for k in range(n):
        places.put(allowed[k * args.threads : (k + 1) * args.threads])
    begin = perf_counter_ns()
    errors = 0
    jobs = list(enumerate(args.inputs))
    if args.longest_first:
        jobs.sort(key=lambda item: -frame_count(item[1]))
    with ProcessPoolExecutor(
        n, mp_context=ctx, initializer=init_worker, initargs=(places, args.model)
    ) as workers:
        pending = {i: workers.submit(transcribe, path) for i, path in jobs}
        for i in range(len(args.inputs)):
            row = pending.pop(i).result()
            print(json.dumps(row, ensure_ascii=False), flush=True)
            errors += int("error" in row)
    places.close()
    print(
        f"{len(args.inputs)} files, {errors} errors, pool lifetime {(perf_counter_ns() - begin) / 1e9:.3f} s",
        file=sys.stderr,
    )
    raise SystemExit(1 if errors else 0)
