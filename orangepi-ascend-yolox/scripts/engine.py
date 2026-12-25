"""CPU and integrated Ascend execution. Dataset, model and buffer lifetimes use ExitStack."""

import json
from time import perf_counter_ns as tick
import numpy as np
from fetch import ROOT, MODELS, digest

INPUT = (1, 3, 416, 416)
OUTPUT = (1, 3549, 85)


def check(code, where):
    if code != 0:
        raise RuntimeError(f"{where} returned {code}")


def result(fn, *args):
    value, status = fn(*args)
    check(status, fn.__name__)
    return value


def cleanup(stack, fn, *args):
    stack.callback(lambda: check(fn(*args), fn.__name__))


def initialize(stack):
    import acl

    start = tick()
    check(acl.init(), "init")
    cleanup(stack, acl.finalize)
    check(acl.rt.set_device(0), "set_device")
    cleanup(stack, acl.rt.reset_device, 0)
    ctx = result(acl.rt.create_context, 0)
    cleanup(stack, acl.rt.destroy_context, ctx)
    soc, mode = acl.get_soc_name(), result(acl.rt.get_run_mode)
    if (soc, mode) != ("Ascend310B1", 0):
        raise RuntimeError(f"expected integrated 310B1, received {soc}, mode {mode}")
    return dict(soc=soc, run_mode=mode, device=0, init_ns=tick() - start)


class Tensor:
    def __init__(self, stack, desc, side, expected):
        import acl

        dims = result(getattr(acl.mdl, f"get_{side}_dims"), desc, 0)["dims"]
        size = getattr(acl.mdl, f"get_{side}_size_by_index")(desc, 0)
        dtype = getattr(acl.mdl, f"get_{side}_data_type")(desc, 0)
        if tuple(dims) != expected or dtype != 0 or size != 4 * np.prod(dims):
            raise ValueError((side, dims, dtype, size))
        self.info = {"shape": dims, "bytes": size, "acl_dtype": dtype}
        self.size = size
        self.ptr = result(acl.rt.malloc, size, 2)
        cleanup(stack, acl.rt.free, self.ptr)
        self.ds = acl.mdl.create_dataset()
        if not self.ds:
            raise MemoryError(side)
        cleanup(stack, acl.mdl.destroy_dataset, self.ds)
        buf = acl.create_data_buffer(self.ptr, size)
        if not buf:
            raise MemoryError(side)
        cleanup(stack, acl.destroy_data_buffer, buf)
        result(acl.mdl.add_dataset_buffer, self.ds, buf)
        assert acl.get_data_buffer_addr(acl.mdl.get_dataset_buffer(self.ds, 0)) == self.ptr


class NPU:
    def __init__(self, stack, name):
        import acl

        path = ROOT / f"models/{name}.om"
        build = json.loads((ROOT / f"measurements/build_{name}.json").read_text("utf-8"))
        if digest(path) != build["om_sha256"]:
            raise ValueError("OM does not match build record")
        start = tick()
        self.model = result(acl.mdl.load_from_file, str(path))
        cleanup(stack, acl.mdl.unload, self.model)
        load = tick()
        desc = acl.mdl.create_desc()
        if not desc:
            raise MemoryError("descriptor")
        cleanup(stack, acl.mdl.destroy_desc, desc)
        check(acl.mdl.get_desc(desc, self.model), "get_desc")
        assert acl.mdl.get_num_inputs(desc) == acl.mdl.get_num_outputs(desc) == 1
        self.x = Tensor(stack, desc, "input", INPUT)
        self.y = Tensor(stack, desc, "output", OUTPUT)
        self.acl = acl
        self.info = dict(
            backend="acl.mdl.execute",
            sha256=build["om_sha256"],
            load_ns=load - start,
            ready_ns=tick() - start,
            input=self.x.info,
            output=self.y.info,
        )

    def infer(self, x):
        acl = self.acl
        if x.dtype != np.float32 or x.shape != INPUT or not x.flags.c_contiguous:
            raise ValueError("contiguous 1x3x416x416 float32 required")
        payload = x.tobytes()
        check(
            acl.rt.memcpy(self.x.ptr, self.x.size, acl.util.bytes_to_ptr(payload), len(payload), 3),
            "device-to-device input",
        )
        before = tick()
        check(acl.mdl.execute(self.model, self.x.ds, self.y.ds), "execute")
        after = tick()
        raw = acl.util.ptr_to_bytes(self.y.ptr, self.y.size)
        return np.frombuffer(raw, dtype=np.float32).reshape(OUTPUT), before, after


class CPU:
    def __init__(self, name, threads):
        import onnxruntime as ort

        path = ROOT / f"models/{name}.onnx"
        checksum = digest(path)
        if checksum != MODELS[path.name][1]:
            raise ValueError("ONNX digest mismatch")
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        start = tick()
        self.session = ort.InferenceSession(
            str(path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        elapsed = tick() - start
        assert self.session.get_providers() == ["CPUExecutionProvider"]
        assert tuple(self.session.get_inputs()[0].shape) == INPUT
        self.info = dict(
            backend="CPUExecutionProvider",
            threads=threads,
            sha256=checksum,
            load_ns=elapsed,
            ready_ns=elapsed,
        )

    def infer(self, x):
        before = tick()
        (y,) = self.session.run(["output"], {"images": x})
        after = tick()
        return y, before, after
