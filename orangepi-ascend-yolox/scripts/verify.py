"""Offline verification of this YOLOX experiment, using only the Python standard library."""

import re
import struct

import quality
import stats
from fetch import ROOT, MODELS, digest
from plan import SAMPLES, VARIANTS, read
from tables import tables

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


def verify_engine(info, build):
    assert info["ready_ns"] >= info["load_ns"] > 0
    if info["backend"] == "CPUExecutionProvider":
        assert info["threads"] in (1, 3) and info["sha256"] == build["onnx_sha256"]
    else:
        assert info["backend"] == "acl.mdl.execute" and info["sha256"] == build["om_sha256"]
        for key, shape, size in zip(
            ("input", "output"), build["shapes"], (2076672, 1206660), strict=True
        ):
            assert info[key] == dict(shape=shape, bytes=size, acl_dtype=0)


def main():
    publication("昇腾", ["examples.png", "quality.png", "latency.png"])
    report = read(DATA / "check/report.json")
    assert report["device"]["soc"] == "Ascend310B1" and report["device"]["run_mode"] == 0
    builds = {}
    for model in VARIANTS:
        b = builds[model] = read(DATA / f"build_{model}.json")
        assert b["model"] == model and b["compile_ns"] > 0 and b["opset"] == 11
        assert b["shapes"] == [[1, 3, 416, 416], [1, 3549, 85]]
        assert "--soc_version=Ascend310B1" in b["command"]
        assert b["onnx_sha256"] == MODELS[model + ".onnx"][1]
        for engine in report[model]["engines"].values():
            verify_engine(engine, b)
        for image, category in SAMPLES.items():
            r = report[model]["images"][image]
            assert r["errors"]["mae"] < 0.02 and r["errors"]["obj_mae"] < 0.01
            for backend in ("cpu1", "cpu3", "npu"):
                assert any(box[0] == category and box[1] >= 0.30 for box in r["boxes"][backend])
    ranges = read(DATA / "ranges.json")
    assert len(ranges) == 16 and all(-1e-6 <= v["low"] <= v["high"] <= 1.000001 for v in ranges)
    for name in ("pilot", "quality", "timing_pilot", "formal"):
        folder = DATA / name
        run = read(folder / "run.json")
        assert run["cpus"] == [0, 1, 2] and run["device"]["soc"] == "Ascend310B1"
        for key, info in run["engines"].items():
            verify_engine(info, builds[key.split("_")[0]])
        if name in ("pilot", "quality"):
            summary = quality.summarize(folder)
            assert summary["images"] == (16 if name == "pilot" else 5000)
            official = read(folder / "coco_check.json")["counts"]
            assert set(official) == set(summary["models"])
            for key, values in summary["models"].items():
                assert set(official[key]) == set(values)
                for point, expected in values.items():
                    assert official[key][point] == {
                        k: expected[k] for k in ("gt", "tp", "fp", "fn", "ignored")
                    }
        else:
            summary = stats.summarize(folder, DATA / "quality")
            assert (summary["preheat"], summary["active"]) == (
                (16, 32) if name == "timing_pilot" else (80, 3456)
            )
        assert summary == read(folder / "summary.json"), name
        print("OK", name)
    print("PASS: OM and CPU records, COCO counts, schedules, output hashes and stage totals")


if __name__ == "__main__":
    main()
