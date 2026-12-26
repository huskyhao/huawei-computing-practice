"""Fetch only the pinned upstream PyTorch class and x4v3 weights. No BasicSR install."""
import argparse
import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REV = "a4abfb2979a7bbff3f69f58f58ae324608821e27"
FILES = {
    "realesr-general-x4v3.pth": (
        "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth",
        "8dc7edb9ac80ccdc30c3a5dca6616509367f05fbc184ad95b731f05bece96292"),
    "srvgg_arch.py": (
        f"https://raw.githubusercontent.com/xinntao/Real-ESRGAN/{REV}/realesrgan/archs/srvgg_arch.py",
        "7419a75e789ca09295266563d74a6d7c08d6c24502af6b0a919b1811d0a0be59")
}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fetch(offline=True):
    folder = ROOT / "models"
    folder.mkdir(exist_ok=True)
    for name, (url, sha) in FILES.items():
        dest = folder / name
        if not dest.exists() and not offline:
            tmp = dest.with_suffix(dest.suffix + ".part")
            args = ["curl", "--fail", "-sSL", "--connect-timeout", "20", "--max-time", "180",
                    "--retry", "3", "-o", str(tmp)]
            try:
                subprocess.run([*args, url], check=True)
            except subprocess.CalledProcessError:
                if name != "realesr-general-x4v3.pth":
                    raise
                # GitHub's official API for this same release asset.
                subprocess.run([*args, "-H", "Accept: application/octet-stream",
                                "https://api.github.com/repos/xinntao/Real-ESRGAN/releases/assets/76259217"],
                               check=True)
            if digest(tmp) != sha:
                raise ValueError(f"bad download {name}, expected {sha}")
            tmp.replace(dest)
        if digest(dest) != sha:
            raise ValueError(f"unrecognized upstream file {name}")
        print(name, sha, "OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    fetch(parser.parse_args().offline)
