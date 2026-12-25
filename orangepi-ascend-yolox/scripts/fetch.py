"""Fetch release artifacts or verify an offline transfer. Never extract whole ZIPs."""

from hashlib import sha256
from pathlib import Path
import argparse
import subprocess

ROOT = Path(__file__).resolve().parents[1]
RELEASE = "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0"
COCO = "https://s3.amazonaws.com/images.cocodataset.org"
MODELS = {
    "nano.onnx": (
        f"{RELEASE}/yolox_nano.onnx",
        "c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d",
    ),
    "tiny.onnx": (
        f"{RELEASE}/yolox_tiny.onnx",
        "427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7",
    ),
}
DATA = {
    "annotations_trainval2017.zip": (
        f"{COCO}/annotations/annotations_trainval2017.zip",
        "113a836d90195ee1f884e704da6304dfaaecff1f023f49b6ca93c4aaae470268",
    ),
    "val2017.zip": (
        f"{COCO}/zips/val2017.zip",
        "4f7e2ccb2866ec5041993c9cf2a952bbed69647b115d0f74da7ce8f4bef82f05",
    ),
}


def digest(path):
    hasher = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            hasher.update(block)
    return hasher.hexdigest()


def fetch(entries, offline=False):
    store = ROOT / "models"
    store.mkdir(exist_ok=True)
    for name, (url, expected) in entries.items():
        path = store / name
        if not path.exists() and not offline:
            temp = path.with_suffix(path.suffix + ".part")
            subprocess.run(
                [
                    "curl",
                    "--fail",
                    "--location",
                    "--retry",
                    "3",
                    "--connect-timeout",
                    "30",
                    "--speed-limit",
                    "1024",
                    "--speed-time",
                    "120",
                    "-o",
                    str(temp),
                    url,
                ],
                check=True,
            )
            if digest(temp) != expected:
                raise ValueError(f"download digest mismatch for {name}")
            temp.replace(path)
        if digest(path) != expected:
            raise ValueError(f"digest mismatch for {name}")
        print(name, expected, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--coco", action="store_true", help="also fetch validation images and annotations")
    cli.add_argument("--offline", action="store_true")
    args = cli.parse_args()
    fetch(MODELS | (DATA if args.coco else {}), args.offline)
