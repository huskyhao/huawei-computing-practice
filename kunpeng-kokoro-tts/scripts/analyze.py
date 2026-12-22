"""Recompute statistics and check raw measurements, WAV and ASR with stdlib."""
import argparse
from collections import Counter
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import re
from statistics import median
import wave

from plan import THREADS, TEXT, SEED, SID, SPEED, SR, normalize, distance


def require(value, context):
    if not value:
        raise ValueError(context)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_wav(path, row):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == row["digest"], str(path))
    with wave.open(str(path), "rb") as src:
        require((src.getframerate(), src.getsampwidth(), src.getnchannels(), src.getnframes())
                == (SR, 2, 1, row["frames"]), str(path))
        content = src.readframes(row["frames"])
        require(len(content) == 2 * row["frames"] and any(content), "truncated/silent WAV")


def validate(dest, full_audio=False, article=False):
    meta = read_json(dest / "run.json")
    for key, ref in dict(threads=list(THREADS), sid=SID, speed=SPEED, rate=SR, text=TEXT,
                         seed=SEED, warmups=1,
                         model_sha256="05d793700b0b507f760c183c0e39bdd6a97b43d32fdc7bf7b54a5179f1b11222").items():
        require(meta[key] == ref, f"Unexpected {key}")
    require(all(meta["init_ns"][str(n)] > 0 for n in THREADS), "initialization times")
    if article:
        require(meta["rounds"] == 7 and meta["affinity"] == list(range(6, 14)), "published plan")
    with (dest / "requests.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    rng = random.Random(meta["seed"])
    total = (meta["rounds"] + 1) * len(THREADS) * len(TEXT)
    require(len(rows) == total, "Incomplete run")
    checks = read_json(dest / "asr.json")
    asr = {c["file"]: c for c in checks}
    require(len(asr) == len(checks) == total, "ASR count")
    for r in range(meta["rounds"] + 1):
        order = list(itertools.product(THREADS, TEXT))
        rng.shuffle(order)
        for slot, (n, key) in enumerate(order):
            item = rows[r*len(order)+slot]
            name = f"r{r:02d}-{n}-{key}.wav"
            for k in item:
                if k in ("key", "digest"):
                    continue
                item[k] = (float if k in ("rms", "peak", "load1") else int)(item[k])
            require((item["round"], item["slot"], item["threads"], item["key"])
                    == (r, slot, n, key), name)
            phases = [item[k] for k in ("prep_ns", "generate_ns", "wav_ns")]
            require(min(phases) > 0 and sum(phases) == item["total_ns"]
                    and item["process_ns"] > 0, name)
            require(SR < item["frames"] < 30*SR and math.isfinite(item["peak"])
                    and 0.005 <= item["rms"] <= item["peak"]
                    and 0 <= item["outside"] <= item["frames"]
                    and item["load1"] >= 0, name)
            require(re.fullmatch(r"[0-9a-f]{64}", item["digest"]), name)
            check = asr[name]
            ref = normalize(TEXT[key])
            edits = distance(ref, normalize(check["hypothesis"]))
            require(check["digest"] == item["digest"] and check["chars"] == len(ref)
                    and edits == check["edits"] and edits <= len(ref)*0.25, name)
            item.update(edits=edits, chars=len(ref))
            if full_audio:
                verify_wav(dest / name, item)
            if article and r == 1 and n == 8:
                verify_wav(Path(f"assets/{key}.wav"), item)
    return meta, [x for x in rows if x["round"]]


def describe(meta, rows):
    output = {}
    for key in TEXT:
        items = [r for r in rows if r["key"] == key]
        for n in THREADS:
            group = [r for r in items if r["threads"] == n]
            latency = [r["total_ns"]/1e9 for r in group]
            duration = [r["frames"]/SR for r in group]
            rtf = [lat/d for lat, d in zip(latency, duration)]
            baseline = [r["total_ns"] for r in items if r["threads"] == 1]
            result = {
                "n": len(group), "audio_s": median(duration), "init_s": meta["init_ns"][str(n)]/1e9,
                "prep_us": median(r["prep_ns"] for r in group)/1e3,
                "generate_s": median(r["generate_ns"] for r in group)/1e9,
                "wav_ms": median(r["wav_ns"] for r in group)/1e6,
                "total_s": median(latency), "total_min_s": min(latency), "total_max_s": max(latency),
                "rtf": median(rtf), "rtf_min": min(rtf), "rtf_max": max(rtf),
                "realtime_count": sum(x <= 1 for x in rtf),
                "cpu_s": median(r["process_ns"] for r in group)/1e9,
                "cpu_ratio": median(r["process_ns"]/r["total_ns"] for r in group),
                "speedup": median(baseline)/median(r["total_ns"] for r in group),
                "faster_than_one": sum(r["total_ns"] < b for r,b in zip(group, baseline)),
                "chars": sum(r["chars"] for r in group), "edits": sum(r["edits"] for r in group),
            }
            output[f"{key}-{n}"] = result
    return dict(groups=output, count=len(rows), realtime_count=sum(v["realtime_count"] for v in output.values()),
                edits=sum(r["edits"] for r in rows), chars=sum(r["chars"] for r in rows),
                outside=sum(r["outside"] for r in rows),
                generate_fraction_min=min(r["generate_ns"]/r["total_ns"] for r in rows),
                load1=[min(x["load1"] for x in rows), max(x["load1"] for x in rows)],
                frames={k:[min(a),max(a)] for k in TEXT
                        for a in [[r["frames"] for r in rows if r["key"] == k]]})


def table(summary):
    lines = [
        "| 文本 | 线程 | 合成调用（秒） | WAV（毫秒） | 完整耗时（秒） | 完整耗时范围（秒） | RTF | 加速比 | 进程 CPU（秒） |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key, label in [("short", "短句"), ("long", "长句")]:
        for n in THREADS:
            d = summary["groups"][f"{key}-{n}"]
            lines.append(
                f"| {label} | {n} | {d['generate_s']:.3f} | {d['wav_ms']:.1f} | "
                f"{d['total_s']:.3f} | {d['total_min_s']:.2f}–{d['total_max_s']:.2f} | "
                f"{d['rtf']:.3f} | {d['speedup']:.2f}× | {d['cpu_s']:.2f} |")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path, nargs="?", default=Path("measurements/formal"))
    p.add_argument("--full-audio", action="store_true", help="Check all private WAV files")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--article", action="store_true", help="Check published table and both linked WAV files")
    a = p.parse_args()
    meta, rows = validate(a.directory, a.full_audio, a.article)
    summary = describe(meta, rows)
    path = a.directory / "summary.json"
    md = table(summary)
    if a.write:
        with path.open("x", encoding="utf-8") as file:
            json.dump(summary, file, ensure_ascii=False, indent=2)
    else:
        require(read_json(path) == summary, "summary.json differs")
    if a.article:
        blog = Path("blog.md").read_text(encoding="utf-8")
        metadata = read_json(Path("metadata.json"))
        require(blog.startswith("# " + metadata["title"]+"\n") and md in blog, "blog title or table")
        require(metadata["category"] == "鲲鹏" and 3 <= len(metadata["tags"]) <= 6, "metadata")
        for name in ("short.wav", "long.wav", "rtf.png", "cpu.png"):
            require(f"(assets/{name})" in blog and Path("assets", name).is_file(), name)
    print(md)
    print("Validated",len(rows),"timed requests and",len(THREADS)*len(TEXT),"warm-ups")


if __name__ == "__main__":
    main()
