"""Diagnostic replay using standalone ORT, kept separate from the service benchmark."""
import csv
import json
import os
from pathlib import Path
import sys
import time
import wave

import numpy as np
import onnxruntime as ort

from plan import SID, SPEED, SR, TEXT, TTS


def trace(folder, threads, data):
    options = ort.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = threads
    options.enable_profiling = True
    options.profile_file_prefix = str(folder / f"trace-{threads}")
    session = ort.InferenceSession(TTS+"model.int8.onnx", options,
                                   providers=["CPUExecutionProvider"])
    # Layout from the v1.1-zh archive. Exclude the two boundary tokens.
    styles = np.fromfile(TTS+"voices.bin", dtype="<f4").reshape(103, 510, 1, 256)
    feeds = []
    for ids in data["tokens"]:
        x = np.array([ids], dtype=np.int64)
        style = styles[SID, x.shape[1]-2]
        values = (x, style, np.array([SPEED], dtype=np.float32))
        feeds.append({node.name: value for node, value in zip(session.get_inputs(), values, strict=True)})
    out = []
    for r in range(3):
        start = time.perf_counter_ns()
        clips = [session.run(None, feed)[0].ravel() for feed in feeds]
        ns = time.perf_counter_ns() - start
        pcm = np.concatenate(clips)
        if (len(pcm) != data["untrimmed_frames"] or not np.isfinite(pcm).all() or
                float(np.max(np.abs(pcm))) < 0.01):
            raise ValueError(f"Unexpected replay output shape or level: {len(pcm)}")
        out.append(dict(round=r, threads=threads, ns=ns, frames=len(pcm)))
        print(out[-1], flush=True)
        with wave.open(str(folder/f"r{r:02d}-{threads}-short.wav"), "wb") as dst:
            dst.setparams((1, 2, SR, 0, "NONE", ""))
            dst.writeframes(np.rint(np.clip(pcm, -1, 1) * 32767).astype("<i2").tobytes())
    events = json.loads(Path(session.end_profiling()).read_text(encoding="utf-8"))
    runs = [e for e in events if e["name"] == "model_run"]
    if len(runs) != len(out) * len(feeds):
        raise ValueError("Missing model_run events")
    kernels = []
    for idx, run in enumerate(runs):
        for event in events:
            if (event["cat"] != "Node" or not event["name"].endswith("_kernel_time") or
                    not (run["ts"] <= event["ts"] < run["ts"] + run["dur"])):
                continue
            a = event["args"]
            kernels.append(dict(threads=threads, round=idx//len(feeds), chunk=idx%len(feeds), op=a["op_name"],
                                duration_us=event["dur"], provider=a["provider"]))
    if not kernels:
        raise ValueError("No kernel events")
    return out, kernels


def main(folder):
    data = json.loads((folder/"input.json").read_text(encoding="utf-8"))
    if data["text"] != TEXT["short"] or data["sid"] != SID or data["speed"] != SPEED:
        raise ValueError("Expected short phrase")
    result = dict(ort=ort.__version__, affinity=sorted(os.sched_getaffinity(0)), runs=[])
    with (folder/"kernels.csv").open("x", newline="", encoding="utf-8") as file:
        for n in (1, 8):
            runs, events = trace(folder, n, data)
            result["runs"] += runs
            if n == 1:
                writer = csv.DictWriter(file, fieldnames=list(events[0]))
                writer.writeheader()
            writer.writerows(events)
    (folder/"replay.json").write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
