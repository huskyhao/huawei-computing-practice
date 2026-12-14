"""Recompute wall/CPU throughputs, paired ratios and packet CRCs offline."""
import argparse
import csv
import json
import re
import sys
import zlib
from pathlib import Path
from statistics import median

sys.dont_write_bytecode = True
from plan import METHODS, LENGTHS, batches

ROOT = Path(__file__).resolve().parents[1]
MEASUREMENTS = ROOT / "measurements"
PASSED = "PASS HWCAP_CRC32 known=cbf43926 offsets=8 lengths=269 kernels=5 outputs=4"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def expected():
    require(zlib.crc32(b"123456789") == 0xcbf43926, "reference")
    data = bytearray()
    x = 0x12345678
    for i in range(4 * max(LENGTHS)):
        x = (1664525 * x + 1013904223) & 0xffffffff
        data.append(x >> 24)
    return {n: [f"{zlib.crc32(data[i*n:(i+1)*n]):08x}" for i in range(4)]
            for n in LENGTHS}


def check_assembly(src, fixed):
    counts = {}
    for method in (METHODS[-2:] if fixed else METHODS):
        asm = (src / (method + ".asm")).read_text("ascii")
        require(f"<{method}>:" in asm and "crc32c" not in asm, method)
        pairs = re.findall(r"\bcrc32x\s+(w\d+),\s*(w\d+)", asm)
        nb = len(re.findall(r"\bcrc32b\b", asm))
        counts[method] = dict(crc32x=len(pairs), crc32b=nb)
        if fixed:
            require(len(pairs) == 32 and not nb and "#0x40" in asm, "64 B specialization")
        elif method == "byte_table":
            require(not pairs and not nb, "compiler replaced table")
        elif method == "hw_byte":
            require(nb and not pairs, method)
        elif method == "hw_word":
            require(pairs and nb, method)
        else:
            require(len(pairs) >= 4 and nb, method)
            require(all(a == b for a, b in pairs[:4]), "unexpected register updates")
            require(len(set(pairs[:4])) == (1 if method == "serial4" else 4),
                    "unexpected CRC dependencies")
    return counts


def stats(values):
    return dict(min=round(min(values), 6), median=round(median(values), 6),
                max=round(max(values), 6))


def analyze(label, fixed, mode):
    src = MEASUREMENTS / label
    require((src / "mode.txt").read_text().strip() == mode, "mode")
    for f in ["ubsan.txt", "check.txt"]:
        require((src / f).read_text().strip() == PASSED, f)
    plan = [v for v in batches(mode) if not fixed or (v[2] == 64 and v[3] >= 3)]
    require((src / "plan.txt").read_text().splitlines() ==
            [" ".join(map(str, row)) for row in plan], "invalid measurement plan")
    with (src / "raw.csv").open(encoding="ascii", newline="") as f:
        rows = list(csv.DictReader(f))
    require(len(plan) == len(rows), f"{label} row count")
    ref = expected()
    values = {}
    totals = dict(minor=0, major=0, voluntary=0, involuntary=0)
    for row, (r, slot, n, idx, reps) in zip(rows, plan):
        m = METHODS[idx]
        require([int(row[k]) for k in ("round", "slot", "length", "reps")] ==
                [r, slot, n, reps] and row["method"] == m, f"row order {row}")
        require([row[f"crc{i}"] for i in range(4)] == ref[n], f"CRC mismatch {row}")
        pages = (4*n + 4095) // 4096
        for when in ("before", "after"):
            require(int(row[f"pages_{when}_node0"]) == pages, "NUMA")
        for k in totals:
            require(int(row[k]) >= 0, k)
            totals[k] += int(row[k])
        for clock in ("wall", "cpu"):
            ns = int(row[clock + "_ns"])
            require(ns > 0, clock)
            values.setdefault((clock, n, m), []).append(4 * n * reps / ns)
    report = dict(batches=len(rows), packets_checked=4*len(rows),
                  page_queries=2*len(rows), counters=totals,
                  instruction_counts=check_assembly(src, fixed), lengths={})
    table = ["| 每包字节 | 实现 | 墙钟 GB/s | CPU GB/s |", "|---:|---|---:|---:|"]
    for n in ([64] if fixed else LENGTHS):
        metrics = dict(crc=ref[n], throughput={}, paired={})
        report["lengths"][str(n)] = metrics
        for m in (METHODS[-2:] if fixed else METHODS):
            speed = {clock: stats(values[clock, n, m]) for clock in ("wall", "cpu")}
            metrics["throughput"][m] = speed
            table.append(f"| {n} | {m} | {speed['wall']['median']:.3f} | {speed['cpu']['median']:.3f} |")
        pairs = [("interleave4", "serial4")]
        if not fixed:
            pairs.extend([("serial4", "hw_word"), ("interleave4", "hw_word"),
                          ("hw_word", "hw_byte"), ("hw_byte", "byte_table")])
        for target, base in pairs:
            item = {}
            metrics["paired"][target + "/" + base] = item
            for clock in ("wall", "cpu"):
                ratios = [a/b for a, b in zip(values[clock, n, target], values[clock, n, base])]
                item[clock] = dict(stats(ratios), wins=sum(x > 1 for x in ratios))
    table += ["", "| 每包字节 | 交错 / 单链四次展开（墙钟中位数） | 最小–最大 | 交错胜出轮数 |",
              "|---:|---:|---:|---:|"]
    for n, data in report["lengths"].items():
        q = data["paired"]["interleave4/serial4"]["wall"]
        table.append(f"| {n} | {q['median']:.3f} | {q['min']:.3f}–{q['max']:.3f} | {q['wins']} |")
    return report, "\n".join(table) + "\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--label")
    p.add_argument("--fixed", action="store_true")
    p.add_argument("--pilot", action="store_true")
    opts = p.add_mutually_exclusive_group(required=True)
    opts.add_argument("--write", action="store_true")
    opts.add_argument("--check", action="store_true")
    args = p.parse_args()
    jobs = [("pilot", False, "pilot"), ("pilot64", True, "pilot"),
            ("formal", False, "formal"), ("fixed64", True, "formal")]
    if args.label:
        require(re.fullmatch(r"[a-zA-Z0-9_-]+", args.label), "label")
        jobs = [(args.label, args.fixed, "pilot" if args.pilot else "formal")]
    else:
        require(not args.fixed and not args.pilot, "use --label with --pilot or --fixed")
    for label, fixed, mode in jobs:
        report, table = analyze(label, fixed, mode)
        for name, contents in [("summary.json", json.dumps(report, indent=2) + "\n"),
                               ("table.md", table)]:
            path = MEASUREMENTS / label / name
            data = contents.encode("utf-8")
            if args.write:
                with path.open("xb") as f:
                    f.write(data)
            else:
                require(path.read_bytes() == data, str(path))
        print(f"PASS {label}: {report['batches']} batches, {report['packets_checked']} CRC values, {report['page_queries']} page queries")


if __name__ == "__main__":
    main()
