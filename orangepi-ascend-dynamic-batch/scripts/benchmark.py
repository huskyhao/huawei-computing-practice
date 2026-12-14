"""Run on the board. Compare identical logical requests, including padding and reassembly."""
import argparse
from contextlib import ExitStack
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import re
from time import perf_counter_ns as tick

import acl
import numpy as np
import onnx
from onnx import numpy_helper

from plan import cases, FIELDS, GEARS, INPUT_BYTES, OUTPUT_BYTES, POOL, SEED, SIZES

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(ret, name):
    if ret:
        raise RuntimeError(f'{name}: status {ret}')


def value(fn, *args):
    obj, ret = fn(*args)
    check(ret, fn.__name__)
    return obj


def cleanup(fn, *args):
    check(fn(*args), fn.__name__)


def dataset(stack, sizes):
    ds = acl.mdl.create_dataset()
    if not ds:
        raise RuntimeError('create_dataset failed')
    stack.callback(cleanup, acl.mdl.destroy_dataset, ds)
    ptrs = []
    for size in sizes:
        ptr = value(acl.rt.malloc, size, 2)  # NORMAL_ONLY
        stack.callback(cleanup, acl.rt.free, ptr)
        buf = acl.create_data_buffer(ptr, size)
        if not buf:
            raise RuntimeError('create_data_buffer failed')
        stack.callback(cleanup, acl.destroy_data_buffer, buf)
        value(acl.mdl.add_dataset_buffer, ds, buf)
        ptrs.append(ptr)
    return ds, ptrs


class Model:
    def __init__(self, name, stack):
        self.name = name
        self.mid = value(acl.mdl.load_from_file, str(ROOT / 'models' / (name + '.om')))
        stack.callback(cleanup, acl.mdl.unload, self.mid)
        d = self.desc = acl.mdl.create_desc()
        if not d:
            raise RuntimeError('create_desc failed')
        stack.callback(cleanup, acl.mdl.destroy_desc, d)
        check(acl.mdl.get_desc(d, self.mid), 'get_desc')
        dyn = name == 'dynamic'
        assert acl.mdl.get_num_inputs(d) == 1 + dyn and acl.mdl.get_num_outputs(d) == 1
        self.ctrl = None
        if dyn:
            self.ctrl = value(acl.mdl.get_input_index_by_name, d, 'ascend_mbatch_shape_data')
            profiles = value(acl.mdl.get_dynamic_batch, d)
            assert profiles['batchCount'] == len(GEARS) and tuple(sorted(profiles['batch'])) == GEARS
            self.data_idx = 1 - self.ctrl
            self.gears = GEARS
        else:
            self.data_idx = 0
            self.gears = (int(name[len('static'):]),)
        sizes = [acl.mdl.get_input_size_by_index(d, i) for i in range(acl.mdl.get_num_inputs(d))]
        self.cap = sizes[self.data_idx]
        output_size = acl.mdl.get_output_size_by_index(d, 0)
        assert self.cap == max(self.gears)*INPUT_BYTES and output_size == max(self.gears)*OUTPUT_BYTES
        assert acl.mdl.get_input_data_type(d, self.data_idx) == acl.mdl.get_output_data_type(d, 0) == 0
        self.inputs, srcs = dataset(stack, sizes)
        self.outputs, dsts = dataset(stack, [output_size])
        self.src, self.dst = srcs[self.data_idx], dsts[0]
        self.info = dict(input_sizes=sizes, output_capacity=output_size, control_index=self.ctrl,
                         data_index=self.data_idx, gears=self.gears, observed_dims={})

    def validate_dims(self, gear):
        fn = acl.mdl.get_cur_output_dims if self.ctrl is not None else acl.mdl.get_output_dims
        dims = value(fn, self.desc, 0)['dims']
        if list(dims) != [gear, 128]:
            raise ValueError(f'{self.name} gear={gear}, got {dims}')
        self.info['observed_dims'][str(gear)] = dims


def request(parts, data, validate=False):
    pack = copy = setting = execute = read = offset = 0
    outputs = []
    start = tick()
    for model, gear, valid in parts:
        a = tick()
        end = offset + valid * INPUT_BYTES
        payload = data[offset:end] + bytes((gear - valid) * INPUT_BYTES)
        offset = end
        b = tick()
        check(acl.rt.memcpy(model.src, model.cap, acl.util.bytes_to_ptr(payload),
                            len(payload), 3), 'D2D')
        c = tick()
        if model.ctrl is not None:
            check(acl.mdl.set_dynamic_batch_size(model.mid, model.inputs, model.ctrl, gear),
                  'set_dynamic_batch_size')
            d = tick()
        else:
            d = c
        check(acl.mdl.execute(model.mid, model.inputs, model.outputs), 'execute')
        e = tick()
        outputs.append(acl.util.ptr_to_bytes(model.dst, valid * OUTPUT_BYTES))
        f = tick()
        if validate:
            model.validate_dims(gear)
        pack += b-a
        copy += c-b
        setting += d-c
        execute += e-d
        read += f-e
    result = b''.join(outputs)
    total = tick()-start
    other = total-pack-copy-setting-execute-read
    return result, (pack, copy, setting, execute, read, other, total)


def prepare(build):
    src = ROOT / 'models/net.onnx'
    assert sha(src) == build['onnx_sha256']
    for key, info in build['models'].items():
        assert info['returncode'] == 0 and sha(ROOT / 'models' / (key + '.om')) == info['sha256']
    u, v = [numpy_helper.to_array(t).astype(np.int32) for t in onnx.load(src).graph.initializer]
    rng = np.random.default_rng(SEED)
    x = rng.integers(-2, 3, (POOL, 128, 256), dtype=np.int32)
    y = np.maximum(x @ u, 0) @ v
    data = {n: [row[:n].astype('float32').tobytes() for row in x] for n in SIZES}
    refs = {n: [row[:n].astype('float32').tobytes() for row in y] for n in SIZES}
    return data, refs, {'x': x, 'u': u, 'v': v, 'cpu': y}


def run(args, out, meta, build, stack):
    data, refs, saved = prepare(build)
    check(acl.init(), 'init')
    stack.callback(cleanup, acl.finalize)
    check(acl.rt.set_device(0), 'set_device')
    stack.callback(cleanup, acl.rt.reset_device, 0)
    ctx = value(acl.rt.create_context, 0)
    stack.callback(cleanup, acl.rt.destroy_context, ctx)
    meta['run_mode'] = value(acl.rt.get_run_mode)
    meta['soc'] = acl.get_soc_name()
    assert meta['run_mode'] == 0 and meta['soc'] == build['soc']
    models = {name: Model(name, stack) for name in build['models']}
    meta['descriptions'] = {name: m.info for name, m in models.items()}
    plans = {}
    for (n, policy), gears in cases():
        left = n
        parts = []
        for g in gears:
            name = 'dynamic' if policy in ('dynamic', 'split') else f'static{g}'
            assert g in models[name].gears and left > 0
            valid = min(g, left)
            parts.append((models[name], g, valid))
            left -= valid
        assert left == 0
        plans[n, policy] = parts
        results = []
        for i in range(POOL):
            raw, _ = request(parts, data[n][i], validate=True)
            arr = np.frombuffer(raw, np.float32).reshape(n, 128)
            np.testing.assert_array_equal(arr, saved['cpu'][i, :n])
            assert raw == refs[n][i]
            results.append(arr)
        saved[f'{policy}_{n}'] = np.stack(results)
        meta['checked'][f'{policy}_{n}'] = hashlib.sha256(saved[f'{policy}_{n}'].tobytes()).hexdigest()
    np.savez_compressed(out / 'reference.npz', **saved)
    print('All output shapes and CPU reference bytes match.', meta['descriptions'], flush=True)
    for (n, _), parts in plans.items():
        for i in range(args.warmup):
            idx = i % POOL
            raw, _ = request(parts, data[n][idx])
            assert raw == refs[n][idx]
    order = list(plans)
    rng = random.Random(SEED)
    with (out / 'requests.csv').open('x', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(FIELDS)
        for rd in range(args.rounds):
            rows = []
            for rep in range(args.repeats):
                rng.shuffle(order)
                idx = (rd * args.repeats + rep) % POOL
                for pos, (n, policy) in enumerate(order):
                    parts = plans[n, policy]
                    raw, metrics = request(parts, data[n][idx])
                    if raw != refs[n][idx]:
                        raise ValueError(f'Output mismatch {rd} {rep} {n} {policy}')
                    rows.append((rd, rep, pos, idx, n, policy, len(parts),
                                 sum(g for m, g, v in parts), *metrics))
            writer.writerows(rows)
            f.flush()
            meta['verified_requests'] += len(rows)
            print('round', rd+1, 'verified', len(rows), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    parser.add_argument('--rounds', type=int, default=11)
    parser.add_argument('--repeats', type=int, default=160)
    parser.add_argument('--warmup', type=int, default=32)
    args = parser.parse_args()
    if not __debug__ or min(args.rounds, args.repeats, args.warmup) < 1:
        raise ValueError('Enable assertions and use positive counts')
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', args.label):
        raise ValueError('Use a simple, fresh output label')
    out = ROOT / 'measurements' / args.label
    out.mkdir(exist_ok=False)
    buildfile = ROOT / 'measurements/build.json'
    build = json.loads(buildfile.read_text())
    meta = dict(vars(args), python=platform.python_version(), numpy=np.__version__,
                affinity=sorted(os.sched_getaffinity(0)), seed=SEED, pool=POOL,
                build_sha256=sha(buildfile), verified_requests=0, checked={},
                scripts={p: sha(ROOT / 'scripts' / p) for p in ('plan.py', 'benchmark.py')})
    with ExitStack() as stack:
        run(args, out, meta, build, stack)
    meta['requests_sha256'] = sha(out / 'requests.csv')
    (out / 'run.json').write_text(json.dumps(meta, indent=2) + '\n')
    print('Verified', meta['verified_requests'], 'requests. Cleanup complete.')


if __name__ == '__main__':
    main()
