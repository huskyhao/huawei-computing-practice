"""Inspect both ONNX graphs and unpack only the TSV-listed mono WAVs."""

from collections import Counter
from hashlib import sha256
import io
from math import prod
import re
import tarfile

import onnx
import soundfile as sf
from common import ROOT, MODELS, RATE, digest, normalize, store

BASE = ROOT / "models"


def inspect(name):
    path = BASE / name
    m = onnx.load(path)
    meta = {e.key: e.value for e in m.metadata_props}
    q = [x for x in m.graph.initializer if x.data_type == onnx.TensorProto.UINT8]
    result = dict(
        bytes=path.stat().st_size,
        sha256=digest(path),
        opset=m.opset_import[0].version,
        node_counts=Counter(x.op_type for x in m.graph.node),
        elements_by_type={
            onnx.TensorProto.DataType.Name(dtype): sum(
                prod(x.dims) for x in m.graph.initializer if x.data_type == dtype
            )
            for dtype in sorted({x.data_type for x in m.graph.initializer})
        },
        uint8_matrices=sum(len(x.dims) == 2 for x in q),
        metadata={k: v for k, v in meta.items() if k not in ("neg_mean", "inv_stddev", "url")},
        cmvn_sha256=sha256((meta["neg_mean"] + "/" + meta["inv_stddev"]).encode()).hexdigest(),
    )
    print(name, result, flush=True)
    return result


def prepare():
    rows = []
    for i, line in enumerate((BASE / "test.tsv").read_text(encoding="utf-8").splitlines()):
        uid, file, raw, ref, _, n, _ = line.split("\t")
        assert re.fullmatch(r"[0-9]+\.wav", file) and normalize(ref)
        rows.append(dict(id=i, sentence=int(uid), file=file, samples=int(n), ref=ref))
    by_path = {"test/" + r["file"]: r for r in rows}
    assert len(rows) == len(by_path) == 945
    out = BASE / "test"
    out.mkdir(exist_ok=True)
    with tarfile.open(BASE / "test.tar.gz", "r|gz") as tf:
        for member in tf:
            if member.name not in by_path:
                continue
            assert member.isfile() and 44 < member.size < 20_000_000
            row = by_path.pop(member.name)
            b = tf.extractfile(member).read()
            info = sf.info(io.BytesIO(b))
            assert (info.samplerate, info.channels, info.frames) == (RATE, 1, row["samples"])
            row["sha256"] = sha256(b).hexdigest()
            path = out / row["file"]
            if not path.exists():
                with path.open("xb") as f:
                    f.write(b)
            assert digest(path) == row["sha256"]
    assert not by_path
    print("Files", len(rows), "duration (s)", sum(r["samples"] for r in rows) / RATE)
    if not (BASE / "index.json").exists():
        store(BASE / "index.json", rows)
    else:
        from common import read

        assert read(BASE / "index.json") == rows
    graphs = {key: inspect(file) for key, file in MODELS.items()}
    assert graphs["int8"]["cmvn_sha256"] == graphs["fp32"]["cmvn_sha256"]
    target = ROOT / "measurements/graphs.json"
    if not target.exists():
        store(target, graphs)
    else:
        from common import read

        assert read(target) == graphs


if __name__ == "__main__":
    prepare()
