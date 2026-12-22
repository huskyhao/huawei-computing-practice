"""Verify public data and article consistently on any machine with Python."""
from hashlib import sha256
from pathlib import Path
import re
from subprocess import run
import sys

from analyze import read_json, require
from plan import TEXT, normalize


def verify():
    for command in (["scripts/analyze.py", "--article"], ["scripts/replay_stats.py"]):
        run([sys.executable, "-B", *command], check=True)
    blog = Path("blog.md").read_text(encoding="utf-8")
    env = read_json(Path("measurements/environment.json"))
    meta = read_json(Path("measurements/formal/run.json"))
    for k in ("python", "numpy", "kernel"):
        require(env[k] == meta[k], k)
    require(env["architecture"] == meta["machine"] and
            env["sherpa-onnx"] == meta["sherpa_onnx"] and
            env["bundled_onnxruntime"] == meta["ort"], "environment")
    checks = read_json(Path("measurements/formal/asr.json"))
    profile = read_json(Path("measurements/replay/summary.json"))
    for n, rec in profile.items():
        us = rec["op_us"]["ConvInteger"]
        row = (f"| {n} | {rec['mean_s']:.3f} 秒 | {us/2e6:.3f} 秒 | "
               f"{100*us/rec['event_us']:.2f}% |")
        require(row in blog, "diagnostic table")
    for key, text in TEXT.items():
        ch = next(z for z in checks if z["file"] == f"r01-8-{key}.wav")
        require(text in blog and normalize(ch["hypothesis"]) in blog, key+" transcript")
    require(re.findall(r"^### (2\.\d)", blog, re.M) == [f"2.{i}" for i in range(1,7)], "headings")
    root = Path.cwd().resolve()
    for file in ("README.md", "blog.md", "sources.md"):
        for href in re.findall(r"\]\(([^)]+)\)",Path(file).read_text(encoding="utf-8")):
            if href.startswith("https://"):
                continue
            target = Path(href).resolve()
            require(target.is_relative_to(root) and target.is_file(), href)
    entries = {}
    for line in Path("manifest-sha256.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = Path(name).resolve()
        require(name not in entries and path.is_relative_to(root) and path.is_file(), name)
        require(sha256(path.read_bytes()).hexdigest() == digest, name)
        entries[name] = digest
    for filename in ("blog.md","README.md","sources.md","metadata.json","requirements.txt",
                     "measurements/formal/requests.csv","measurements/replay/kernels.csv",
                     "assets/rtf.png","assets/cpu.png","assets/short.wav","assets/long.wav"):
        require(filename in entries, "manifest: "+filename)
    print("OK:", len(entries), "SHA-256 digests, Markdown references, versions and published audio")


if __name__ == "__main__":
    verify()
