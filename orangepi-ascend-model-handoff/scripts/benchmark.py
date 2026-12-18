"""Synchronous two-OM inference with three application-level handoff policies."""
import argparse
from contextlib import ExitStack
import csv
import hashlib
import json
import os
import platform
import re
from time import perf_counter_ns as tick

import acl
import numpy as np
import onnx
from onnx import numpy_helper

from plan import (ROOT, MODEL_DIMS, BATCH, FEATURES, HIDDEN, OUTPUT, POOL, METHODS,
                  X_BYTES, H_BYTES, Y_BYTES, INPUT_SEED, ORDER_SEED, FIELDS, digest, schedule)


def check(ret, op):
    if ret != 0:
        raise RuntimeError(f'{op}: {ret}')


def call(fn, *args):
    obj, ret = fn(*args)
    check(ret, fn.__name__)
    return obj


def release(fn, obj):
    check(fn(obj), fn.__name__)


def allocate(stack, size):
    ptr = call(acl.rt.malloc, size, 2)  # ACL_MEM_MALLOC_NORMAL_ONLY
    stack.callback(release, acl.rt.free, ptr)
    return ptr


def dataset(stack, ptr, size):
    ds = acl.mdl.create_dataset()
    if not ds:
        raise RuntimeError('create_dataset returned NULL')
    stack.callback(release, acl.mdl.destroy_dataset, ds)
    buf = acl.create_data_buffer(ptr, size)
    if not buf:
        raise RuntimeError('create_data_buffer returned NULL')
    stack.callback(release, acl.destroy_data_buffer, buf)
    call(acl.mdl.add_dataset_buffer, ds, buf)
    actual = acl.mdl.get_dataset_buffer(ds, 0)
    assert acl.get_data_buffer_addr(actual) == ptr and acl.get_data_buffer_size_v2(actual) == size
    return ds


def describe(desc, direction):
    def get(prop):
        return getattr(acl.mdl, 'get_' + direction + '_' + prop)
    dims = call(get('dims'), desc, 0)['dims']
    return dict(shape=dims, bytes=get('size_by_index')(desc, 0),
                dtype=get('data_type')(desc, 0), format=get('format')(desc, 0))


def load(stack, key):
    mid = call(acl.mdl.load_from_file, str(ROOT / 'models' / (key+'.om')))
    stack.callback(release, acl.mdl.unload, mid)
    d = acl.mdl.create_desc()
    if not d:
        raise RuntimeError('create_desc returned NULL')
    stack.callback(release, acl.mdl.destroy_desc, d)
    check(acl.mdl.get_desc(d, mid), 'get_desc')
    assert acl.mdl.get_num_inputs(d) == acl.mdl.get_num_outputs(d) == 1
    info = {side:describe(d, side) for side in ('input','output')}
    for side, width in zip(('input','output'), MODEL_DIMS[key]):
        rec = info[side]
        assert rec['shape'] == [BATCH, width] and rec['bytes'] == BATCH*width*4
        assert rec['dtype'] == 0  # ACL_FLOAT
    return mid, info


def reference():
    build = json.loads((ROOT/'measurements/build.json').read_text())
    weights = {}
    for key in MODEL_DIMS:
        item = build['models'][key]
        source = ROOT/'models'/(key+'.onnx')
        assert item['returncode'] == 0 and digest(source) == item['onnx_sha256']
        assert digest(ROOT/'models'/(key+'.om')) == item['om_sha256']
        weights[key] = {w.name:numpy_helper.to_array(w) for w in onnx.load(source).graph.initializer}
    assert weights['front']['u'].tobytes() == weights['full']['u'].tobytes()
    assert weights['back']['v'].tobytes() == weights['full']['v'].tobytes()
    u, v = [weights['full'][name].astype(np.int32) for name in ('u','v')]
    x = np.random.default_rng(INPUT_SEED).integers(-2, 3, (POOL, BATCH, FEATURES), dtype=np.int32)
    h = np.maximum(x@u, 0)
    y = h@v
    assert len({t.tobytes() for t in y}) == POOL
    return x, u, v, h, y


def run(args, out, meta, stack):
    x, u, v, h, y = reference()
    payloads = [row.astype('float32').tobytes() for row in x]
    middle = [row.astype('float32').tobytes() for row in h]
    expected = [row.astype('float32').tobytes() for row in y]
    check(acl.init(), 'init')
    stack.callback(lambda:check(acl.finalize(), 'finalize'))
    check(acl.rt.set_device(0), 'set_device')
    stack.callback(release, acl.rt.reset_device, 0)
    ctx = call(acl.rt.create_context, 0)
    stack.callback(release, acl.rt.destroy_context, ctx)
    meta['run_mode'] = call(acl.rt.get_run_mode)
    meta['soc'] = acl.get_soc_name()
    assert meta['run_mode'] == 0 and meta['soc'] == 'Ascend310B1'
    models, specs = {}, {}
    for name in MODEL_DIMS:
        models[name], specs[name] = load(stack, name)
    print('Descriptors', specs, flush=True)
    assert specs['front']['output'] == specs['back']['input']
    assert specs['front']['input'] == specs['full']['input']
    assert specs['back']['output'] == specs['full']['output']
    meta['descriptors'] = specs
    px, pa, pb, py = [allocate(stack, n) for n in (X_BYTES,H_BYTES,H_BYTES,Y_BYTES)]
    dx = dataset(stack, px, X_BYTES)
    da = dataset(stack, pa, H_BYTES)
    db = dataset(stack, pb, H_BYTES)
    shared = dataset(stack, pa, H_BYTES)   # New descriptor, same storage as da
    dy = dataset(stack, py, Y_BYTES)
    def addr(ds):
        return acl.get_data_buffer_addr(acl.mdl.get_dataset_buffer(ds, 0))
    assert len({px, pa, pb, py}) == 4
    assert addr(da) == addr(shared) != addr(db) and da != shared
    meta['buffers'] = dict(shared_address=addr(da)==addr(shared), separate_address=addr(da)!=addr(db),
                           distinct_descriptors=da!=shared)
    front, back, full = [models[k] for k in ('front','back','full')]
    def request(mode, payload, detailed):
        # The short-timer control measures only the outside interval.
        direct = mode == 'shared'
        target = shared if direct else db
        start = tick()
        check(acl.rt.memcpy(px, X_BYTES, acl.util.bytes_to_ptr(payload), X_BYTES, 3), 'input')
        if detailed:
            t1 = tick()
        if mode == 'merged':
            check(acl.mdl.execute(full, dx, dy), 'full')
            if detailed:
                t2 = t3 = t1
                t4 = tick()
        else:
            check(acl.mdl.execute(front, dx, da), 'front')
            if detailed:
                t2 = tick()
            if mode == 'python_bytes':
                tmp = acl.util.ptr_to_bytes(pa, H_BYTES)
                check(acl.rt.memcpy(pb, H_BYTES, acl.util.bytes_to_ptr(tmp), H_BYTES, 3), 'from_bytes')
                del tmp
            elif mode == 'd2d':
                check(acl.rt.memcpy(pb, H_BYTES, pa, H_BYTES, 3), 'D2D')
            if detailed:
                t3 = tick()
            check(acl.mdl.execute(back, target, dy), 'back')
            if detailed:
                t4 = tick()
        result = acl.util.ptr_to_bytes(py, Y_BYTES)
        end = tick()
        if not detailed:
            return result, ('',)*6 + (end-start,)
        stages = (t1-start, t2-t1, t3-t2, 0 if mode=='merged' else t4-t3,
                  t4-t1 if mode=='merged' else 0, end-t4, end-start)
        return result, stages

    # Fill every buffer with a sentinel to catch missing writes, stale output
    # and incomplete copies. No sentinel operations occur during benchmarking.
    arrays = dict(x=x, u=u, v=v)
    meta['validation'] = {}
    for mode in METHODS:
        mids, finals = [], []
        for i in range(POOL):
            for ptr, size in [(pa,H_BYTES),(pb,H_BYTES),(py,Y_BYTES)]:
                check(acl.rt.memset(ptr, size, 255, size), 'memset')
            result, _ = request(mode, payloads[i], True)
            assert result == expected[i], (mode, i, 'output')
            finals.append(np.frombuffer(result, np.float32).reshape(BATCH,OUTPUT))
            if mode != 'merged':
                raw = acl.util.ptr_to_bytes(pa, H_BYTES)
                assert raw == middle[i], (mode, i, 'intermediate')
                other = acl.util.ptr_to_bytes(pb, H_BYTES)
                assert other == (b'\xff'*H_BYTES if mode=='shared' else raw)
                mids.append(np.frombuffer(raw, np.float32).reshape(BATCH,HIDDEN))
        arrays[mode] = np.stack(finals)
        info = {'final_sha256':hashlib.sha256(arrays[mode].tobytes()).hexdigest()}
        if mids:
            arrays[mode+'_h'] = np.stack(mids)
            info['intermediate_sha256'] = hashlib.sha256(arrays[mode+'_h'].tobytes()).hexdigest()
        meta['validation'][mode] = info
    np.savez_compressed(out/'validation.npz', **arrays)
    print('PASS: sentinel tests, intermediate tensors, outputs and pointers', flush=True)
    detailed = not args.outer_only
    for mode in METHODS:
        for j in range(args.warmup):
            i = j%POOL
            result,_ = request(mode, payloads[i], detailed)
            assert result == expected[i]
    rows = []
    for rd, rep, slot, i, mode in schedule(args.rounds, args.repeats):
        result, times = request(mode, payloads[i], detailed)
        if result != expected[i]:
            raise ValueError(f'Output mismatch {rd} {rep} {mode} {i}')
        rows.append((rd,rep,slot,i,mode,*times))
        if slot == len(METHODS)-1 and rep == args.repeats-1:
            print('round', rd+1, 'checked requests', len(rows), flush=True)
    with (out/'requests.csv').open('x', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(FIELDS)
        w.writerows(rows)
    meta['verified_requests'] = len(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--label', required=True)
    p.add_argument('--rounds', type=int, default=11)
    p.add_argument('--repeats', type=int, default=300)
    p.add_argument('--warmup', type=int, default=36)
    p.add_argument('--outer-only', action='store_true')
    args = p.parse_args()
    if not __debug__ or not re.fullmatch(r'[A-Za-z0-9_-]+', args.label):
        raise ValueError('Enable assertions and use a simple output label')
    if min(args.rounds,args.repeats,args.warmup) < 1:
        raise ValueError('Counts must be positive')
    out = ROOT/'measurements'/args.label
    out.mkdir(exist_ok=False)
    meta = dict(vars(args), python=platform.python_version(), numpy=np.__version__, onnx=onnx.__version__,
                affinity=sorted(os.sched_getaffinity(0)), pool=POOL, input_seed=INPUT_SEED,
                order_seed=ORDER_SEED, build_sha256=digest(ROOT/'measurements/build.json'),
                scripts={n:digest(ROOT/'scripts'/n) for n in ('benchmark.py','plan.py')})
    with ExitStack() as stack:
        run(args, out, meta, stack)
    meta['requests_sha256'] = digest(out/'requests.csv')
    (out/'run.json').write_text(json.dumps(meta, indent=2)+'\n')
    print('Verified', meta['verified_requests'], 'requests; cleanup complete.')


if __name__ == '__main__':
    main()
