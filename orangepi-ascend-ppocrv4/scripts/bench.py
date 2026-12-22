"""Preflight, warm-up, then paired OCR requests on a single board."""
import argparse
from contextlib import ExitStack
import csv
import json
import os
import platform
import re
from time import perf_counter_ns as tick

import numpy as np
import onnxruntime as ort
import PIL
from PIL import Image
from device import init_device, OM
from fetch import ROOT, MODEL, SHA, digest
from plan import FIELDS, MODES, SEED, WIDTHS, schedule, edits


class CPU:
    def __init__(self, threads):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        opts.inter_op_num_threads = 1
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.session = ort.InferenceSession(str(MODEL), opts, providers=["CPUExecutionProvider"])
        assert self.session.get_providers() == ["CPUExecutionProvider"]
        assert self.session.get_inputs()[0].name == "x"

    def infer(self, x):
        return self.session.run(None, {"x": x})[0]


def prepare(im, width):
    new_w = min(width, (im.width * 48 + im.height-1)//im.height)
    scaled = im.resize((new_w, 48), Image.Resampling.BILINEAR)
    bgr = np.asarray(scaled, dtype=np.float32)[:, :, ::-1]
    batch = np.zeros((1, 3, 48, width), np.float32)
    batch[0, :, :, :new_w] = ((bgr / 255.0 - 0.5) / 0.5).transpose(2, 0, 1)
    return batch


def ids_to_text(ids, alphabet):
    return "".join(alphabet[i] for j, i in enumerate(ids)
                   if i and (j == 0 or i != ids[j-1]))


def recognize(engine, im, width, alphabet, is_om):
    t0 = tick()
    x = prepare(im, width)
    t1 = tick()
    if is_om:
        y, t2, t3 = engine.infer(x)
        t4 = tick()
    else:
        t2 = t1
        y = engine.infer(x)
        t3 = t4 = tick()
    ids = y[0].argmax(axis=1).tolist()
    text = ids_to_text(ids, alphabet)
    t5 = tick()
    return text, (t1-t0, t2-t1, t3-t2, t4-t3, t5-t4, t5-t0), ids, y


def bench(args, stack, folder):
    build = ROOT / "measurements/build.json"
    spec = json.loads(build.read_text())
    assert digest(MODEL) == spec["onnx_sha256"] == SHA
    for w in WIDTHS:
        assert digest(ROOT/f"models/rec{w}.om") == spec["models"][str(w)]["sha256"]
    index = ROOT / "corpus/index.json"
    corpus = json.loads(index.read_text(encoding="utf-8"))["rows"]
    if args.pilot:
        corpus = [corpus[j] for j in (0, 4, 29, 36, 55, 65)]
    truth, images = {}, {}
    for item in corpus:
        i = item["id"]
        img = ROOT / "corpus" / (i+".png")
        assert digest(img) == item["sha256"]
        with Image.open(img) as im:
            images[i] = im.convert("RGB")
        truth[i] = item["text"]
    run = dict(python=platform.python_version(), numpy=np.__version__, pillow=PIL.__version__,
               ort=ort.__version__, affinity=sorted(os.sched_getaffinity(0)), seed=SEED,
               args=vars(args), index_sha256=digest(index), build_sha256=digest(build),
               scripts={p:digest(ROOT/"scripts"/p) for p in ("bench.py", "device.py", "plan.py")},
               loads_ns={}, descriptors={}, load_start=os.getloadavg())
    engines = {}
    for threads in (1, 3):
        begin = tick()
        cpu = CPU(threads)
        run["loads_ns"][f"cpu{threads}"] = tick()-begin
        for w in WIDTHS:
            engines[f"cpu{threads}", w] = cpu
    chars = cpu.session.get_modelmeta().custom_metadata_map["character"].split("\n")
    alphabet = [""] + chars + [" "]
    assert len(alphabet) == 6625 and ids_to_text([2, 2, 0, 2], alphabet) == chars[1]*2
    start = tick()
    run.update(init_device(stack))
    run["loads_ns"]["acl_init"] = tick()-start
    for w in WIDTHS:
        start = tick()
        om = OM(stack, w)
        run["loads_ns"][f"om{w}"] = tick()-start
        engines["npu", w] = om
        run["descriptors"][w] = om.spec
    print("Loaded", run, flush=True)

    def request(i, b, w):
        return recognize(engines[b, w], images[i], w, alphabet, b == "npu")

    predictions, tests, used, tensors = {}, [], {}, {}
    for i in images:
        for b, w in MODES:
            text, _, ids, y = request(i, b, w)
            assert y.shape == (1, w//8, 6625) and np.isfinite(y).all()
            err = float(np.abs(y.sum(axis=2)-1).max())
            assert y.min() >= -0.001 and y.max() <= 1.001 and err < 0.01, (i,b,w,err)
            ref = tensors[f"cpu1_{w}_{i}"] if b != "cpu1" else y
            diff = np.abs(ref - y)
            tensors[f"{b}_{w}_{i}"] = y.copy()
            predictions[i,b,w] = text
            used.update({str(idx): alphabet[idx] for idx in ids})
            tests.append(dict(id=i, backend=b, width=w, text=text, path=ids,
                              edits=edits(truth[i], text), max_sum_error=err,
                              max_diff=float(diff.max()), mae=float(diff.mean())))
    for b, w in MODES:
        exact = sum(predictions[i,b,w] == t for i,t in truth.items())
        print("Preflight", b,w,exact,"/",len(truth), flush=True)
        assert exact >= len(truth)*0.45
    for w in WIDTHS:
        assert sum(predictions[i,"cpu1",w] == predictions[i,"npu",w]
                   for i in images) >= 0.85*len(images)
    np.savez_compressed(folder/"scores.npz", **tensors)
    del tensors
    save(folder/"validation.json", dict(used=used, checks=tests))
    ids = list(images)
    for b, w in MODES:
        for j in range(args.warmup):
            i = ids[j % len(ids)]
            assert request(i, b, w)[0] == predictions[i,b,w]
    print("Warmup complete", flush=True)
    rows = []
    run["load_before_measurement"] = os.getloadavg()
    for r, i, slot, b, w in schedule(ids, args.rounds):
        text, times, _, _ = request(i, b, w)
        assert text == predictions[i,b,w], (r,i,b,w,text)
        rows.append((r,i,slot,b,w,text,*times))
        if len(rows) % (len(images)*len(MODES)) == 0:
            print(r+1, "rounds,", len(rows), "checked", flush=True)
    run["load_end"] = os.getloadavg()
    with (folder/"requests.csv").open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    run["csv_sha256"] = digest(folder/"requests.csv")
    run["validation_sha256"] = digest(folder/"validation.json")
    return run


def save(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--rounds", type=int, default=9)
    parser.add_argument("--warmup", type=int, default=12)
    args = parser.parse_args()
    assert __debug__ and re.fullmatch("[A-Za-z0-9_-]+", args.label)
    assert min(args.rounds, args.warmup) > 0
    out = ROOT / "measurements" / args.label
    out.mkdir(exist_ok=False)
    with ExitStack() as stack:
        meta = bench(args, stack, out)
    save(out/"run.json", meta)
    print("PASS: all predictions checked and ACL resources released")
