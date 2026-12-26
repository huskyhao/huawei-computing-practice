"""One model per process. Caller owns an ExitStack until inference is finished."""
import json
from time import perf_counter_ns as tick

import numpy as np

from fetch import ROOT, digest


def require(rc, api):
    if rc != 0:
        raise RuntimeError(f"{api} returned {rc}")
    return rc


def call(fn, *params):
    result, status = fn(*params)
    require(status, fn.__name__)
    return result


def release(stack, fn, *args):
    stack.callback(lambda: require(fn(*args), fn.__name__))


class Tensor:
    def __init__(self, stack, desc, side, expected):
        import acl
        self.shape = tuple(call(getattr(acl.mdl, f"get_{side}_dims"), desc, 0)["dims"])
        dtype = getattr(acl.mdl, f"get_{side}_data_type")(desc, 0)
        self.size = getattr(acl.mdl, f"get_{side}_size_by_index")(desc, 0)
        if dtype != 0 or self.shape != expected or self.size != 4 * np.prod(expected):
            raise ValueError((side, self.shape, dtype, self.size, expected))
        self.ptr = call(acl.rt.malloc, self.size, 2)  # ACL_MEM_MALLOC_NORMAL_ONLY
        release(stack, acl.rt.free, self.ptr)
        self.ds = acl.mdl.create_dataset()
        if not self.ds:
            raise MemoryError(side)
        release(stack, acl.mdl.destroy_dataset, self.ds)
        buf = acl.create_data_buffer(self.ptr, self.size)
        if not buf:
            raise MemoryError(side)
        release(stack, acl.destroy_data_buffer, buf)
        call(acl.mdl.add_dataset_buffer, self.ds, buf)
        if acl.get_data_buffer_addr(acl.mdl.get_dataset_buffer(self.ds, 0)) != self.ptr:
            raise ValueError("unexpected data buffer")


class NPU:
    def __init__(self, stack, h, w):
        import acl
        self.acl = acl
        key = f"x4_{h}x{w}"
        model_path = ROOT / "models" / (key + ".om")
        build = json.loads((ROOT / "measurements" / (key + ".json")).read_text())
        if digest(model_path) != build["om_sha256"]:
            raise ValueError("OM file differs from the ATC build record")
        start = tick()
        init_rc = require(acl.init(), "init")
        release(stack, acl.finalize)
        require(acl.rt.set_device(0), "set_device")
        release(stack, acl.rt.reset_device, 0)
        ctx = call(acl.rt.create_context, 0)
        release(stack, acl.rt.destroy_context, ctx)
        soc, mode = acl.get_soc_name(), call(acl.rt.get_run_mode)
        if soc != "Ascend310B1" or mode != 0:
            raise RuntimeError(f"expected integrated Ascend310B1 in ACL_DEVICE mode, got {soc} {mode}")
        ready = tick()
        self.model, rc = acl.mdl.load_from_file(str(model_path))
        require(rc, "load_from_file")
        loaded = tick()
        release(stack, acl.mdl.unload, self.model)
        desc = acl.mdl.create_desc()
        if not desc:
            raise MemoryError("model descriptor")
        release(stack, acl.mdl.destroy_desc, desc)
        require(acl.mdl.get_desc(desc, self.model), "get_desc")
        if acl.mdl.get_num_inputs(desc) != 1 or acl.mdl.get_num_outputs(desc) != 1:
            raise ValueError("expected one input and one output")
        self.x = Tensor(stack, desc, "input", (1, 3, h, w))
        self.y = Tensor(stack, desc, "output", (1, 3, 4*h, 4*w))
        self.evidence = dict(backend="npu", soc=soc, run_mode=mode, init_rc=init_rc,
                             load_rc=rc, init_ns=ready-start, load_ns=loaded-ready, ready_ns=tick()-start,
                             input=list(self.x.shape), output=list(self.y.shape), sha256=build["om_sha256"],
                             input_bytes=self.x.size, output_bytes=self.y.size)
        self.calls = 0
        self.execute_rc = None

    def run(self, rgb):
        if rgb.dtype != np.float32 or rgb.shape != self.x.shape or not rgb.flags.c_contiguous:
            raise ValueError("expected contiguous NCHW float32")
        acl = self.acl
        t0 = tick()
        payload = rgb.tobytes()
        # The integrated board reports ACL_DEVICE, so both pointers are on-device.
        require(acl.rt.memcpy(self.x.ptr, self.x.size, acl.util.bytes_to_ptr(payload),
                              len(payload), 3), "D2D input")
        t1 = tick()
        self.execute_rc = require(acl.mdl.execute(self.model, self.x.ds, self.y.ds), "execute")
        t2 = tick()
        raw = acl.util.ptr_to_bytes(self.y.ptr, self.y.size)
        result = np.frombuffer(raw, np.float32).reshape(self.y.shape)
        t3 = tick()
        self.calls += 1
        return result, (t1-t0, t2-t1, t3-t2)


class CPU:
    def __init__(self, threads=2):
        import onnxruntime as ort
        path = ROOT / "models/x4.onnx"
        sha = digest(path)
        if sha != json.loads((ROOT / "measurements/export.json").read_text())["onnx_sha256"]:
            raise ValueError("ONNX file differs from export")
        cfg = ort.SessionOptions()
        cfg.intra_op_num_threads = threads
        cfg.inter_op_num_threads = 1
        cfg.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        cfg.add_session_config_entry("session.intra_op.allow_spinning", "0")
        t = tick()
        self.session = ort.InferenceSession(str(path), sess_options=cfg, providers=["CPUExecutionProvider"])
        elapsed = tick()-t
        if self.session.get_providers() != ["CPUExecutionProvider"]:
            raise RuntimeError(self.session.get_providers())
        self.evidence = dict(backend="cpu", provider="CPUExecutionProvider", ort=ort.__version__,
                             threads=threads, load_ns=elapsed, ready_ns=elapsed, sha256=sha)
        self.calls = 0
        self.execute_rc = None

    def run(self, x):
        start = tick()
        y, = self.session.run(["sr"], {"rgb": x})
        ns = tick()-start
        self.calls += 1
        return y, (0, ns, 0)
