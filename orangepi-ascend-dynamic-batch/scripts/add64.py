"""Add a 64-row profile without touching the first set of artifacts."""
import json
import subprocess
import time

from build import ROOT, digest

src = ROOT / 'models/net.onnx'
target = ROOT / 'models/plus64.om'
record = ROOT / 'measurements/plus64.json'
base = json.loads((ROOT / 'measurements/build.json').read_text())
if record.exists() or target.exists() or digest(src) != base['onnx_sha256']:
    raise RuntimeError('Duplicate build or mismatched source')
cmd = [v.replace('models/dynamic', 'models/plus64').replace('1,16,32,128','1,16,32,64,128')
       for v in base['models']['dynamic']['command']]
print(' '.join(cmd), flush=True)
t = time.monotonic()
with (ROOT / 'logs/plus64.atc.log').open('x') as f:
    ret = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, timeout=480)
data = dict(command=cmd, seconds=time.monotonic()-t, returncode=ret.returncode,
            onnx_sha256=digest(src), soc=base['soc'])
if target.is_file():
    data.update(sha256=digest(target), bytes=target.stat().st_size)
record.write_text(json.dumps(data, indent=2)+'\n')
print(data)
ret.check_returncode()
assert target.is_file()
