"""Repack four CC BY input examples as browser-friendly, metadata-free PCM16 WAV."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import struct
import tarfile
import wave
import numpy as np

from common import ROOT, RATE, normalize, store, read
from score import items

CHOSEN = {866: "heritage", 813: "feathers", 749: "insects", 277: "ratio"}


def pcm16(b, n):
    # Specific to the 32-bit floating-point WAVE files in this FLEURS archive.
    assert b[:4] == b"RIFF" and b[8:12] == b"WAVE"
    parts = {}
    offset = 12
    while offset + 8 <= len(b):
        tag, length = struct.unpack_from("<4sI", b, offset)
        parts[tag] = b[offset + 8 : offset + 8 + length]
        offset += 8 + length + (length & 1)
    code, ch, rate, _, _, bits = struct.unpack_from("<HHIIHH", parts[b"fmt "])
    assert (code, ch, rate, bits) == (3, 1, RATE, 32)
    x = np.frombuffer(parts[b"data"], dtype="<f4")
    assert len(x) == n and np.isfinite(x).all()
    samples = np.clip(np.rint(x * 32768), -32768, 32767).astype("<i2")
    blob = BytesIO()
    with wave.open(blob, "wb") as wf:
        wf.setparams((1, 2, RATE, n, "NONE", ""))
        wf.writeframes(samples.tobytes())
    return blob.getvalue()


def build(source, out):
    rows = {r["id"]: r for r in items(source)}
    wanted = {"test/" + rows[i]["file"]: i for i in CHOSEN}
    report = []
    out.mkdir(exist_ok=True)
    with tarfile.open(ROOT / "models/test.tar.gz", "r|gz") as tf:
        for member in tf:
            if member.name not in wanted:
                continue
            i = wanted.pop(member.name)
            r = rows[i]
            b = tf.extractfile(member).read()
            assert sha256(b).hexdigest() == r["sha256"]
            wav = pcm16(b, r["samples"])
            dest = out / (CHOSEN[i] + ".wav")
            if dest.exists():
                assert dest.read_bytes() == wav
            else:
                dest.write_bytes(wav)
            report.append(
                dict(
                    id=i,
                    source=r["file"],
                    source_sha256=r["sha256"],
                    file=dest.name,
                    sha256=sha256(wav).hexdigest(),
                    samples=r["samples"],
                    source_text=(ROOT / "models/test.tsv")
                    .read_text("utf-8")
                    .splitlines()[i]
                    .split("\t")[2],
                    ref=normalize(r["ref"]),
                    **{k: v["text"] for k, v in r["predictions"].items()},
                )
            )
    assert not wanted
    return sorted(report, key=lambda r: -r["id"])


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("--quality", type=Path, default=ROOT / "measurements/quality")
    cli.add_argument("--out", type=Path, default=ROOT / "assets")
    opt = cli.parse_args()
    samples = build(opt.quality, opt.out)
    record = opt.quality.parent / "examples.json"
    if record.exists():
        assert read(record) == samples
    else:
        store(record, samples)
    print(samples)
