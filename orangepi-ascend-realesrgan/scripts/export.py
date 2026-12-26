"""Export SRVGGNetCompact, keeping the complete PyTorch forward pass."""
import ast
import json
from collections import Counter

import numpy as np
import onnx
import onnxruntime as ort
import torch
from torch import nn
from torch.nn import functional as F

from fetch import ROOT, REV, FILES, digest, fetch

MODELS = ROOT / "models"


def reference():
    fetch()
    # The only BasicSR dependency in this file is the registry decorator.
    path = MODELS / "srvgg_arch.py"
    cls, = [node for node in ast.parse(path.read_text("utf8")).body
            if isinstance(node, ast.ClassDef) and node.name == "SRVGGNetCompact"]
    cls.decorator_list = []
    scope = dict(nn=nn, F=F, __name__="srvgg")
    exec(compile(ast.Module(body=[cls], type_ignores=[]), path.name, "exec"), scope)
    net = scope["SRVGGNetCompact"](num_in_ch=3, num_out_ch=3, num_feat=64, num_conv=32,
                                  upscale=4, act_type="prelu")
    params = torch.load(MODELS / "realesr-general-x4v3.pth", map_location="cpu", weights_only=True)
    net.load_state_dict(params["params"], strict=True)
    return net.eval()


def main():
    torch.set_num_threads(2)
    torch.manual_seed(731)
    net = reference()
    oname = MODELS / "x4.onnx"
    checks = ROOT / "measurements"
    checks.mkdir(exist_ok=True)
    if oname.exists() or (checks / "export.json").exists():
        raise FileExistsError("export into an unused project copy")
    with torch.no_grad():
        torch.onnx.export(net, torch.zeros(1, 3, 160, 160), str(oname), input_names=["rgb"],
                          output_names=["sr"], opset_version=13, dynamo=False,
                          dynamic_axes={"rgb": {2: "height", 3: "width"}, "sr": {2: "h4", 3: "w4"}})
    model = onnx.load(oname)
    onnx.checker.check_model(model)
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 2
    ort_net = ort.InferenceSession(str(oname), sess_options=opt, providers=["CPUExecutionProvider"])
    record = dict(revision=REV, files={name: item[1] for name, item in FILES.items()},
                  onnx_sha256=digest(oname), opset=model.opset_import[0].version,
                  operators=Counter(node.op_type for node in model.graph.node), denoise=1,
                  torch=torch.__version__, onnx=onnx.__version__, ort=ort.__version__, samples=[])
    rng = np.random.default_rng(731)
    for h, w in [(160, 160), (53, 91), (192, 256)]:
        rgb = rng.integers(0, 256, (h, w, 3), np.uint8)
        rgb[:h//3, :w//3] = [253, 10, 25]
        rgb[:h//3, w//3:2*w//3] = [10, 230, 15]
        rgb[:h//3, 2*w//3:] = [30, 10, 244]
        x = np.ascontiguousarray(rgb.transpose(2, 0, 1)[None], np.float32) / 255
        with torch.no_grad():
            y = net(torch.from_numpy(x)).numpy()
        z, = ort_net.run(["sr"], {"rgb": x})
        diff = np.abs(y - z)
        if not (z.shape == y.shape == (1, 3, 4*h, 4*w) and diff.max() < 0.003 and diff.mean() < 2e-5):
            raise ValueError((z.shape, diff.max(), diff.mean()))
        record["samples"].append(dict(shape=list(x.shape), out=list(y.shape), max=float(diff.max()),
                                      mae=float(diff.mean()), rgb_sha256=__import__("hashlib").sha256(rgb).hexdigest()))
        if h == 160:
            for key, arr in [("rgb", rgb), ("torch", y)]:
                path = MODELS / (key + ".npy")
                np.save(path, arr, allow_pickle=False)
                record[key + "_sha256"] = digest(path)
    print(json.dumps(record, indent=2))
    (checks / "export.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
