"""Build static OM files. Saves ATC output and fusion reports separately."""

from collections import Counter
from math import prod
from time import perf_counter_ns
import json
import subprocess
import onnx
from fetch import ROOT, MODELS, digest, fetch


def build(name):
    source = ROOT / "models" / (name + ".onnx")
    target = source.with_suffix(".om")
    report = ROOT / "measurements" / ("build_" + name + ".json")
    work = ROOT / "logs" / ("atc_" + name)
    if target.exists() or report.exists():
        raise FileExistsError(name)
    model = onnx.load(source)
    onnx.checker.check_model(model)
    graph = model.graph
    assert len(graph.input) == len(graph.output) == 1
    assert graph.input[0].name == "images"
    shapes = [
        [v.dim_value for v in tensor.type.tensor_type.shape.dim]
        for tensor in (graph.input[0], graph.output[0])
    ]
    assert shapes == [[1, 3, 416, 416], [1, 3549, 85]]
    command = [
        "atc",
        "--framework=5",
        f"--model=../../models/{name}.onnx",
        "--input_format=NCHW",
        "--input_shape=images:1,3,416,416",
        "--soc_version=Ascend310B1",
        f"--output=../../models/{name}",
    ]
    work.mkdir(parents=True)
    print(name, shapes, " ".join(command), flush=True)
    with (work / "atc.log").open("x") as log:
        start = perf_counter_ns()
        subprocess.run(command, cwd=work, check=True, stdout=log, stderr=subprocess.STDOUT)
        elapsed = perf_counter_ns() - start
    record = dict(
        model=name,
        command=command,
        cwd=work.relative_to(ROOT).as_posix(),
        onnx_sha256=digest(source),
        om_sha256=digest(target),
        compile_ns=elapsed,
        onnx_bytes=source.stat().st_size,
        om_bytes=target.stat().st_size,
        opset=model.opset_import[0].version,
        shapes=shapes,
        node_types=Counter(n.op_type for n in graph.node),
        initializer_elements=sum(prod(w.dims) for w in graph.initializer),
        grouped_conv=sum(
            any(a.name == "group" and a.i > 1 for a in n.attribute)
            for n in graph.node
            if n.op_type == "Conv"
        ),
    )
    print(record, flush=True)
    with report.open("x") as f:
        json.dump(record, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    fetch(MODELS, offline=True)
    (ROOT / "measurements").mkdir(exist_ok=True)
    for variant in ("nano", "tiny"):
        build(variant)
