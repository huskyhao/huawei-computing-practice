"""Synchronous pyACL calls for an integrated device. No CPU fallback."""
import sys
from time import perf_counter_ns as tick

import acl
import numpy as np

from fetch import ROOT


def check(rc, name):
    if rc:
        raise RuntimeError(f"{name} returned {rc}")


def call(fn, *args):
    obj, rc = fn(*args)
    check(rc, fn.__name__)
    return obj


def remember(stack, fn, *args):
    stack.callback(lambda: check(fn(*args), fn.__name__))


def init_device(stack):
    check(acl.init(), "init")
    remember(stack, acl.finalize)
    check(acl.rt.set_device(0), "set_device")
    remember(stack, acl.rt.reset_device, 0)
    ctx = call(acl.rt.create_context, 0)
    remember(stack, acl.rt.destroy_context, ctx)
    soc, mode = acl.get_soc_name(), call(acl.rt.get_run_mode)
    if (soc, mode) != ("Ascend310B1", 0):
        raise RuntimeError((soc, mode))
    return dict(soc=soc, run_mode=mode)


class Buffer:
    def __init__(self, stack, desc, side):
        def field(name):
            return getattr(acl.mdl, f"get_{side}_{name}")(desc, 0)
        self.shape, rc = field("dims")
        check(rc, "dims")
        self.shape = self.shape["dims"]
        self.size = field("size_by_index")
        assert field("data_type") == 0 and self.size == 4 * np.prod(self.shape)
        self.ptr = call(acl.rt.malloc, self.size, 2)
        remember(stack, acl.rt.free, self.ptr)
        self.ds = acl.mdl.create_dataset()
        assert self.ds
        remember(stack, acl.mdl.destroy_dataset, self.ds)
        buf = acl.create_data_buffer(self.ptr, self.size)
        assert buf
        remember(stack, acl.destroy_data_buffer, buf)
        call(acl.mdl.add_dataset_buffer, self.ds, buf)
        assert acl.get_data_buffer_addr(acl.mdl.get_dataset_buffer(self.ds, 0)) == self.ptr


class OM:
    def __init__(self, stack, width):
        self.mid = call(acl.mdl.load_from_file, str(ROOT / f"models/rec{width}.om"))
        remember(stack, acl.mdl.unload, self.mid)
        desc = acl.mdl.create_desc()
        assert desc
        remember(stack, acl.mdl.destroy_desc, desc)
        check(acl.mdl.get_desc(desc, self.mid), "get_desc")
        assert acl.mdl.get_num_inputs(desc) == acl.mdl.get_num_outputs(desc) == 1
        self.x = Buffer(stack, desc, "input")
        self.y = Buffer(stack, desc, "output")
        self.spec = dict(input=self.x.shape, output=self.y.shape,
                         in_bytes=self.x.size, out_bytes=self.y.size)
        print("OM descriptor", self.spec, flush=True, file=sys.stderr)
        assert self.x.shape == [1, 3, 48, width]
        assert self.y.shape == [1, width//8, 6625]

    def infer(self, x):
        assert x.nbytes == self.x.size and x.flags.c_contiguous
        raw = x.tobytes()
        check(acl.rt.memcpy(self.x.ptr, self.x.size, acl.util.bytes_to_ptr(raw),
                            len(raw), 3), "device copy")
        a = tick()
        check(acl.mdl.execute(self.mid, self.x.ds, self.y.ds), "execute")
        b = tick()
        payload = acl.util.ptr_to_bytes(self.y.ptr, self.y.size)
        y = np.frombuffer(payload, dtype=np.float32).reshape(self.y.shape)
        return y, a, b
