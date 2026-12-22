"""Compile two static widths from the SAME checked ONNX."""
from collections import Counter
import json
from pathlib import Path
import subprocess
from time import perf_counter
import onnx
from fetch import ROOT, MODEL, SHA, acquire, digest

if __name__ == "__main__":
    acquire()
    m = onnx.load(MODEL)
    onnx.checker.check_model(m)
    assert len(m.graph.input) == len(m.graph.output) == 1
    assert m.graph.input[0].name == "x"
    chars = next(p.value for p in m.metadata_props if p.key == "character").split("\n")
    assert len(chars) + 2 == 6625
    print(m.graph.input[0], m.graph.output[0], "Dictionary:", len(chars), flush=True)
    info = dict(onnx_sha256=SHA, onnx_bytes=MODEL.stat().st_size,
                opset=m.opset_import[0].version, dictionary=len(chars),
                nodes=Counter(n.op_type for n in m.graph.node), models={})
    for folder in ("logs", "measurements"):
        (ROOT / folder).mkdir(exist_ok=True)
    for width in (320, 160):
        model = ROOT / f"models/rec{width}.om"
        if model.exists():
            raise FileExistsError(model)
        cmd = ["atc", "--framework=5", "--model=models/rec.onnx",
               "--soc_version=Ascend310B1", "--input_format=NCHW",
               f"--input_shape=x:1,3,48,{width}", f"--output=models/rec{width}"]
        print(" ".join(cmd), flush=True)
        start = perf_counter()
        with (ROOT / f"logs/atc{width}.log").open("x") as f:
            subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=ROOT, check=True)
        info["models"][width] = dict(command=cmd, seconds=perf_counter()-start,
                                     sha256=digest(model), size=model.stat().st_size)
        print(info["models"][width], flush=True)
    with (ROOT / "measurements/build.json").open("x") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
