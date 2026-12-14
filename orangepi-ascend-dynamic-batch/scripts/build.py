"""Generate a synthetic, exactly checkable MLP. Compile one multi-batch and four static OMs."""
from pathlib import Path
import hashlib
import json
import subprocess
import time

import acl
import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper
from onnx.reference import ReferenceEvaluator

ROOT = Path(__file__).resolve().parents[1]
GEARS = (1, 16, 32, 128)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build():
    models = ROOT / 'models'
    models.mkdir(exist_ok=False)
    logs = ROOT / 'logs'
    logs.mkdir(exist_ok=True)
    (ROOT / 'measurements').mkdir(exist_ok=True)
    summary = ROOT / 'measurements/build.json'
    if summary.exists():
        raise FileExistsError(summary)
    seed = 310
    rng = np.random.default_rng(seed)
    weights = [rng.integers(-2, 3, shape, dtype=np.int32).astype('float32')
               for shape in [(256, 512), (512, 128)]]
    graph = helper.make_graph([
        helper.make_node('MatMul', ['x', 'u'], ['a']),
        helper.make_node('Relu', ['a'], ['b']),
        helper.make_node('MatMul', ['b', 'v'], ['y'])],
        'batch_test', [helper.make_tensor_value_info('x', TensorProto.FLOAT, ['N', 256])],
        [helper.make_tensor_value_info('y', TensorProto.FLOAT, ['N', 128])],
        [numpy_helper.from_array(w, name) for w, name in zip(weights, ['u', 'v'])])
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid('', 13)], ir_version=8)
    onnx.checker.check_model(model)
    src = models / 'net.onnx'
    onnx.save(model, src)
    ref = ReferenceEvaluator(model)
    for n in GEARS:
        x = rng.integers(-2, 3, (n, 256), dtype=np.int32)
        expected = np.maximum(x @ weights[0].astype('int32'), 0) @ weights[1].astype('int32')
        actual, = ref.run(None, {'x': x.astype('float32')})
        np.testing.assert_array_equal(actual, expected)
    soc = acl.get_soc_name()
    record = dict(soc=soc, seed=seed, gears=GEARS, onnx=onnx.__version__, numpy=np.__version__,
                  onnx_sha256=digest(src), onnx_checked_rows=sum(GEARS), models={})
    for n in (-1, *GEARS):
        name = 'dynamic' if n == -1 else 'static' + str(n)
        om = models / (name + '.om')
        cmd = ['atc', '--framework=5', '--model=models/net.onnx', '--output=models/' + name,
               '--soc_version=' + soc, '--input_format=ND', f'--input_shape=x:{n},256',
               '--precision_mode=must_keep_origin_dtype', '--log=error']
        if n == -1:
            cmd.append('--dynamic_batch_size=' + ','.join(map(str, GEARS)))
        print(' '.join(cmd), flush=True)
        start = time.monotonic()
        with (logs / (name + '.atc.log')).open('w') as f:
            result = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, timeout=480)
        info = dict(command=cmd, seconds=time.monotonic()-start, returncode=result.returncode)
        if om.is_file():
            info.update(sha256=digest(om), bytes=om.stat().st_size)
        record['models'][name] = info
        summary.write_text(json.dumps(record, indent=2) + '\n')
        print(name, info, flush=True)
        result.check_returncode()
        if not om.is_file():
            raise FileNotFoundError(om)


if __name__ == '__main__':
    build()
