"""Recompute published SenseVoice results without ONNX models or third-party packages."""

import re
import math
from random import Random
import struct
import wave

from common import MODELS, RATE, ROOT, SEED, digest, normalize, read
import score
import stats
from tables import tables
import workers_stats
import dispatch_stats

DATA = ROOT / "measurements"


def publication(category, figures):
    if not __debug__:
        raise RuntimeError("Run without -O")
    files = {}
    for line in (ROOT / "manifest-sha256.txt").read_text(encoding="utf-8").splitlines():
        checksum, name = line.split("  ", 1)
        path = ROOT / name
        assert path.resolve().is_relative_to(ROOT) and name not in files
        assert digest(path) == checksum, name
        files[name] = checksum
    meta = read(ROOT / "metadata.json")
    assert set(meta) == {"category", "title", "tags"} and meta["category"] == category
    assert 3 <= len(set(meta["tags"])) == len(meta["tags"]) <= 6
    blog = (ROOT / "blog.md").read_text(encoding="utf-8")
    heads = [
        "# " + meta["title"],
        "## 一、实验目的",
        "## 二、实验内容",
        "### 2.1 实验平台与软件版本",
        "### 2.2 模型介绍与实验方案",
        "### 2.3 模型部署与实验步骤",
        "### 2.4 测试方法",
        "### 2.5 实验结果",
        "### 2.6 结果分析",
        "## 三、实验结论",
    ]
    assert re.findall(r"^#{1,3} .+$", blog, flags=re.M) == heads
    assert "blog.md" in files and "scripts/verify.py" in files
    for name, body in tables().items():
        assert blog.count(body) == 1, name
    assert {s for s in files if s.startswith("assets/")} == {"assets/" + s for s in figures}
    for name in figures:
        path = ROOT / "assets" / name
        assert "(assets/" + name + ")" in blog
        if name.endswith(".png"):
            with path.open("rb") as f:
                assert f.read(8) == b"\x89PNG\r\n\x1a\n"
                assert f.read(8) == b"\x00\x00\x00\rIHDR"
                w, h = struct.unpack(">II", f.read(8))
                assert w >= 800 and h >= 450
    for name in ("blog.md", "README.md", "sources.md"):
        for target in re.findall(r"\]\(([^)]+)\)", (ROOT / name).read_text(encoding="utf-8")):
            if target.startswith("https://"):
                continue
            link = target.split("#")[0]
            assert (
                link == "manifest-sha256.txt"
                or link in files
                or (link.endswith("/") and any(e.startswith(link) for e in files))
            ), (name, link)
    print("OK", len(files), "SHA-256 records, article tables, links and media")


def waveform(case, source):
    report = read(DATA / "wave_check.json")
    original = ROOT / "samples/heritage-f32.wav"
    assert digest(original) == report["sha256"]["float"] == case["source_sha256"]
    assert report["sha256"]["pcm16"] == case["sha256"]
    b = original.read_bytes()
    assert b[:4] == b"RIFF" and b[8:16] == b"WAVEfmt " and b[38:42] == b"fact" and b[50:54] == b"data"
    assert struct.unpack_from("<HHI", b, 20) == (3, 1, RATE)
    n = case["samples"]
    assert report["samples"] == n and report["threads"] == 8
    x = struct.unpack_from(f"<{n}f", b, 58)
    with wave.open(str(ROOT / "assets" / case["file"]), "rb") as f:
        y = struct.unpack(f"<{n}h", f.readframes(n))
    assert all(max(-32768, min(32767, round(v * 32768))) == w for v, w in zip(x, y, strict=True))
    errors = [abs(v - w / 32768) for v, w in zip(x, y, strict=True)]
    assert max(errors) == report["max_abs"] and sum(e != 0 for e in errors) == report["changed"]
    assert math.isclose(math.fsum(errors) / n, report["mean_abs"], rel_tol=1e-12)
    rng = Random(SEED + 7)
    for m in MODELS:
        d = report["models"][m]
        trials = d["records"]
        assert len(trials) == 6
        repeats = {}
        for r in range(3):
            order = ["float", "pcm16"]
            rng.shuffle(order)
            for sig, entry in zip(order, trials[2 * r : 2 * r + 2], strict=True):
                assert (entry["round"], entry["signal"]) == (r, sig)
                pair = (entry["text"], entry["ids"])
                assert repeats.setdefault(sig, pair) == pair
        assert repeats["float"] == (case[m], source["predictions"][m]["ids"])
        assert repeats["pcm16"][0] == case["int8"]
        if m == "fp32":
            (change,) = d["argmax_changes"]
            assert (change["frame"], change["float_token"], change["pcm16_token"]) == (47, "作", "做")
            a, b = (pair[1] for pair in (repeats["float"], repeats["pcm16"]))
            assert [(v, w) for v, w in zip(a, b, strict=True) if v != w] == [
                (change["float_id"], change["pcm16_id"])
            ]
            assert change["float_gap"] > 0 and change["pcm16_gap"] > 0
        else:
            assert not d["argmax_changes"] and repeats["float"] == repeats["pcm16"]
    print("OK source samples, PCM16 rounding, 12 waveform checks and transcript differences")


def main():
    examples = read(DATA / "examples.json")
    assert len(examples) == 4
    publication(
        "鲲鹏",
        ["accuracy.png", "threads.png", "workers.png", "dispatch.png", *[e["file"] for e in examples]],
    )
    graphs = read(DATA / "graphs.json")
    fetch = (ROOT / "scripts/fetch.sh").read_text(encoding="utf-8")
    assert graphs["fp32"]["cmvn_sha256"] == graphs["int8"]["cmvn_sha256"]
    for model in MODELS:
        g = graphs[model]
        assert g["opset"] == 13 and g["sha256"] in fetch
        assert g["metadata"]["lang_zh"] == "3" and g["metadata"]["with_itn"] == "14"
    assert graphs["fp32"]["node_counts"]["MatMul"] == 421
    ops = graphs["int8"]["node_counts"]
    assert (
        ops["DynamicQuantizeLinear"] == ops["MatMulInteger"] == graphs["int8"]["uint8_matrices"] == 281
    )
    assert ops["MatMul"] == 140
    quality = DATA / "quality"
    for name in ("pilot", "quality", "timing_pilot", "formal", "workers", "dispatch"):
        folder = DATA / name
        run = read(folder / "run.json")
        assert run["cpus"] == list(range(8, 24)), name
        if name in ("pilot", "quality"):
            actual = score.summarize(folder)
            assert actual["all"]["count"] == (8 if name == "pilot" else 945)
        elif name == "dispatch":
            actual = dispatch_stats.summarize(folder, quality)
            assert run["rounds"] == 7 and len(run["groups"]) == 48
        elif name == "workers":
            actual = workers_stats.summarize(folder, quality)
            assert run["rounds"] == 5 and all(v["jobs"] == 160 for v in actual.values())
        else:
            actual = stats.summarize(folder, quality)
            if name == "formal":
                assert (actual["active"], actual["preheat"]) == (1120, 30)
        assert actual == read(folder / "summary.json"), name
        print("OK", name)
    edits = read(quality / "edit_check.json")
    assert edits["count"] == 1890
    totals = read(quality / "summary.json")["all"]
    for model in MODELS:
        assert sum(edits[model].values()) == totals[model]["edits"]
    records = {r["file"]: r for r in score.items(quality)}
    for item in examples:
        path = ROOT / "assets" / item["file"]
        source = records[item["source"]]
        assert item["source_sha256"] == source["sha256"] and digest(path) == item["sha256"]
        assert source["id"] == item["id"] and normalize(source["ref"]) == item["ref"]
        with wave.open(str(path), "rb") as f:
            assert (f.getnchannels(), f.getframerate(), f.getsampwidth()) == (1, RATE, 2)
            assert f.getnframes() == item["samples"] == source["samples"]
            assert len(f.readframes(f.getnframes())) == item["samples"] * 2
        for m in MODELS:
            assert source["predictions"][m]["text"] == item[m]
    case = next(e for e in examples if e["file"] == "heritage.wav")
    waveform(case, records[case["source"]])
    assert set(stats.launch(DATA / "load.json")) == set(MODELS)
    initial = records["10026684690566417990.wav"]
    for item in read(DATA / "load.json")["rows"]:
        assert item["text"] == initial["predictions"][item["model"]]["text"]
    print("PASS: graphs, paired CER, load, samples, phase timing and process scheduling")


if __name__ == "__main__":
    main()
