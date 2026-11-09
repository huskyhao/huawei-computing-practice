"""Optional independent NumPy check of private saved logits (not required for public CSV review)."""
import json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
meta=json.loads((ROOT/'measurements/formal/run.json').read_text())
with np.load(ROOT/'measurements/formal/validation_outputs.npz') as d:
 y=d['labels'];cpu=d['cpu_reference'];assert np.array_equal(d['cpu_normalize'],d['prepacked_f32']) and np.array_equal(d['cpu_normalize'],d['graph_u8'])
 for method,v in meta['validation'].items():
  out=d[method];error=out-cpu
  assert out.shape==(360,10) and np.isfinite(out).all()
  assert int(np.sum(out.argmax(1)==y))==v['correct']
  assert float(np.max(np.abs(error)))==v['max_abs_error']
  assert abs(float(np.sqrt(np.mean(error.astype(np.float64)**2)))-v['rmse'])<1e-12
print('PASS: saved logits independently reproduce exact cross-path equality, accuracy and errors.')
