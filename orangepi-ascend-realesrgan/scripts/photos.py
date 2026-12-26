"""Check original CC0 photos, then create fixed reference crops and LR images."""
import argparse
import json
from pathlib import Path
import subprocess
import time

from PIL import Image, ImageOps, features
from fetch import ROOT, digest


def prepare(raw, out, offline):
    files = json.loads((ROOT/"measurements/photos.json").read_text("utf8"))
    raw.mkdir(exist_ok=True, parents=True)
    hi, lo = out/"references", out/"inputs"
    hi.mkdir(parents=True, exist_ok=True)
    lo.mkdir(parents=True, exist_ok=True)
    records = {}
    for key, p in files.items():
        assert p["license"] == "CC0" and p["url"].startswith("https://upload.wikimedia.org/")
        path = raw / (str(p["id"]) + ".jpg")
        if not path.exists() and not offline:
            tmp = path.with_suffix(".part")
            subprocess.run(["curl", "--fail", "-sSL", "--retry", "3", "-A",
                            "RealESRGANResearch/1.0 (https://github.com/huskyhao/huawei-computing-practice)",
                            "-o", str(tmp), p["url"]], check=True)
            if digest(tmp) != p["sha256"]:
                raise ValueError(f"original changed: Commons page {p['id']}")
            tmp.rename(path)
            time.sleep(1)
        assert digest(path) == p["sha256"] and path.stat().st_size == p["bytes"]
        with Image.open(path) as img:
            im = ImageOps.exif_transpose(img).convert("RGB")
        assert im.size == (p["width"], p["height"])
        # Crop to 4:3 and resize without stretching. Do not carry EXIF or ICC metadata.
        hr = ImageOps.fit(im, (1024,768), method=Image.Resampling.LANCZOS, centering=(.5,.5))
        hr.info.clear()
        lr = hr.resize((256,192), Image.Resampling.BICUBIC)
        hr.save(hi / (key+".png"))
        lr.save(lo / (key+".png"))
        records[key] = dict(hr=digest(hi / (key+".png")), lr=digest(lo / (key+".png")))
    assert len(records) == 24
    (out/"prepared.json").write_text(json.dumps(records, indent=2)+"\n")
    expected=ROOT/"measurements/prepared.json"
    if expected.is_file() and records!=json.loads(expected.read_text("utf8")):
        raise ValueError("Fixed PNG hashes differ. Check the image environment in README.md. "
                         f"JPEG={features.version('jpg')}, libjpeg-turbo={features.version('libjpeg_turbo')}, "
                         f"zlib={features.version('zlib')}. Original source hashes were verified.")
    print("24 CC0 files verified, references and inputs in", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=Path("private/commons"))
    parser.add_argument("--out", type=Path, default=Path("private/prepared"))
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    prepare(args.raw, args.out, args.offline)
