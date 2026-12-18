"""Build both stages and their composition from one set of weights."""
import json
import subprocess
import time

import acl
import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper
from onnx.reference import ReferenceEvaluator

from plan import ROOT, BATCH, FEATURES, HIDDEN, OUTPUT, MODEL_DIMS, WEIGHT_SEED, digest


def build():
    models = ROOT / 'models'
    models.mkdir(exist_ok=False)
    logs = ROOT / 'logs'
    logs.mkdir(exist_ok=True)
    (ROOT / 'measurements').mkdir(exist_ok=True)
    record = ROOT / 'measurements/build.json'
    if record.exists():
        raise FileExistsError(record)
    rng = np.random.default_rng(WEIGHT_SEED)
    u = rng.integers(-2, 3, (FEATURES, HIDDEN), dtype=np.int32)
    v = rng.integers(-2, 3, (HIDDEN, OUTPUT), dtype=np.int32)
    left = [helper.make_node('MatMul', ['x','u'], ['p']), helper.make_node('Relu', ['p'], ['h'])]
    right = [helper.make_node('MatMul', ['h','v'], ['y'])]
    wu = numpy_helper.from_array(u.astype(np.float32), 'u')
    wv = numpy_helper.from_array(v.astype(np.float32), 'v')
    specs = {'front': ('x','h', left, [wu]), 'back': ('h','y', right, [wv]),
             'full': ('x','y', left+right, [wu,wv])}
    soc = acl.get_soc_name()
    info = dict(soc=soc, onnx=onnx.__version__, numpy=np.__version__, seed=WEIGHT_SEED,
                build_script=digest(ROOT / 'scripts/build.py'), models={})
    x = rng.integers(-2, 3, (BATCH, FEATURES), dtype=np.int32)
    h = np.maximum(x@u, 0)
    y = h@v
    vals = dict(x=x, h=h, y=y)
    for name, (src, dst, nodes, weights) in specs.items():
        ni, no = MODEL_DIMS[name]
        graph = helper.make_graph(nodes, name,
            [helper.make_tensor_value_info(src, TensorProto.FLOAT, [BATCH, ni])],
            [helper.make_tensor_value_info(dst, TensorProto.FLOAT, [BATCH, no])], weights)
        net = helper.make_model(graph, opset_imports=[helper.make_opsetid('',13)], ir_version=8)
        onnx.checker.check_model(net)
        source = models/(name+'.onnx')
        onnx.save(net, source)
        got, = ReferenceEvaluator(net).run(None, {src: vals[src].astype(np.float32)})
        np.testing.assert_array_equal(got, vals[dst])
        info['models'][name] = dict(onnx_sha256=digest(source), reference_elements=got.size)
    print('Three ONNX references agree with integer matrix products.', flush=True)
    for name, (src, _, _, _) in specs.items():
        om = models/(name+'.om')
        cmd = ['atc', '--framework=5', '--model=models/'+name+'.onnx','--output=models/'+name,
               '--soc_version='+soc, '--input_format=ND',
               f'--input_shape={src}:{BATCH},{MODEL_DIMS[name][0]}',
               '--precision_mode=must_keep_origin_dtype','--log=error']
        print(' '.join(cmd), flush=True)
        start = time.monotonic()
        with (logs/(name+'.atc.log')).open('x') as f:
            proc = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, timeout=480)
        item = info['models'][name]
        item.update(command=cmd, seconds=time.monotonic()-start, returncode=proc.returncode)
        if om.is_file():
            item.update(om_sha256=digest(om), bytes=om.stat().st_size)
        record.write_text(json.dumps(info, indent=2)+'\n')
        print(name, item, flush=True)
        proc.check_returncode()
        if not om.is_file():
            raise FileNotFoundError(om)


if __name__ == '__main__':
    build()
