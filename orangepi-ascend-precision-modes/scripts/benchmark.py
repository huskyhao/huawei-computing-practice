"""Same ONNX weights and inputs, separately compiled precision-mode models."""
import argparse,csv,hashlib,json,platform,random,time
from pathlib import Path
import acl
import numpy as np
import onnx
from onnx import numpy_helper
ROOT=Path(__file__).resolve().parents[1]
def check(ret,op):
 if ret:raise RuntimeError(f'{op}: ACL error {ret}')

class Model:
    def __init__(self, mode):
        self.mid = self.desc = None
        try:
            self.mid, ret = acl.mdl.load_from_file(str(ROOT / "models" / (mode + ".om")))
            check(ret, "load_from_file")
            self.desc = acl.mdl.create_desc()
            if not self.desc:
                raise RuntimeError("create_desc returned NULL")
            check(acl.mdl.get_desc(self.desc, self.mid), "get_desc")
            assert acl.mdl.get_num_inputs(self.desc) == 1
            assert acl.mdl.get_num_outputs(self.desc) == 1
            assert acl.mdl.get_input_size_by_index(self.desc, 0) == 8192
            assert acl.mdl.get_output_size_by_index(self.desc, 0) == 1280
            assert acl.mdl.get_input_data_type(self.desc, 0) == 0
            assert acl.mdl.get_output_data_type(self.desc, 0) == 0
            in_dims, ret = acl.mdl.get_input_dims(self.desc, 0)
            check(ret, "get_input_dims")
            out_dims, ret = acl.mdl.get_output_dims(self.desc, 0)
            check(ret, "get_output_dims")
            assert in_dims["dims"] == [32, 64]
            assert out_dims["dims"] == [32, 10]
        except BaseException:
            self.close()
            raise

    def close(self):
        errors = []
        if self.desc is not None:
            errors.append(("destroy_desc", acl.mdl.destroy_desc(self.desc)))
            self.desc = None
        if self.mid is not None:
            errors.append(("unload", acl.mdl.unload(self.mid)))
            self.mid = None
        for op, ret in errors:
            check(ret, op)


class Memory:
    def __init__(self):
        self.input = self.output = None
        try:
            self.input, ret = acl.rt.malloc(8192, 2)  # ACL_MEM_MALLOC_NORMAL_ONLY
            check(ret, "malloc(input)")
            self.output, ret = acl.rt.malloc(1280, 2)
            check(ret, "malloc(output)")
        except BaseException:
            self.close()
            raise

    def close(self):
        errors = []
        for attr in ("input", "output"):
            ptr = getattr(self, attr)
            if ptr is not None:
                errors.append((f"free({attr})", acl.rt.free(ptr)))
                setattr(self, attr, None)
        for op, ret in errors:
            check(ret, op)


class Datasets:
    """Own dataset and data-buffer descriptors, but never their backing memory."""
    def __init__(self, memory):
        self.input = self.output = None
        self.buffers = []
        try:
            for attr, size in (("input", 8192), ("output", 1280)):
                ds = acl.mdl.create_dataset()
                if not ds:
                    raise RuntimeError("create_dataset returned NULL")
                setattr(self, attr, ds)
                buf = acl.create_data_buffer(getattr(memory, attr), size)
                if not buf:
                    raise RuntimeError("create_data_buffer returned NULL")
                self.buffers.append(buf)
                _, ret = acl.mdl.add_dataset_buffer(ds, buf)
                check(ret, "add_dataset_buffer")
        except BaseException:
            self.close()
            raise

    def close(self):
        errors = []
        for buf in self.buffers:
            errors.append(("destroy_data_buffer", acl.destroy_data_buffer(buf)))
        self.buffers.clear()
        for attr in ("input", "output"):
            ds = getattr(self, attr)
            if ds is not None:
                errors.append(("destroy_dataset", acl.mdl.destroy_dataset(ds)))
                setattr(self, attr, None)
        for op, ret in errors:
            check(ret, op)




def main():
 p=argparse.ArgumentParser();p.add_argument('--label',default='formal');p.add_argument('--rounds',type=int,default=9);p.add_argument('--repeats',type=int,default=1200);args=p.parse_args()
 out=ROOT/'measurements'/args.label;out.mkdir(parents=True,exist_ok=False)
 compiled=json.loads((ROOT/'measurements/compile.json').read_text())
 modes=[m for m,v in compiled['modes'].items() if v['status']=='compiled']
 with np.load(ROOT/'models/test_data.npz') as d:x=d['x'];y=d['y'];recorded_cpu=d['reference_logits']
 with np.load(ROOT/'models/weights.npz') as w:weights={name:w[name] for name in w.files}
 graph=onnx.load(str(ROOT/'models/digits_b32.onnx'))
 initializers={v.name:numpy_helper.to_array(v) for v in graph.graph.initializer}
 for name,value in weights.items():assert np.array_equal(initializers[name],value)
 cpu=np.maximum(x@weights['w1']+weights['b1'],0)@weights['w2']+weights['b2']
 cpu_delta=float(np.max(np.abs(cpu-recorded_cpu)))
 assert np.allclose(cpu,recorded_cpu,atol=1e-4,rtol=1e-5)
 blocks=[];valid=[]
 for off in range(0,len(x),32):
  n=min(32,len(x)-off);block=np.zeros((32,64),np.float32);block[:n]=x[off:off+n]
  blocks.append(block.tobytes());valid.append(n)
 meta={'rounds':args.rounds,'repeats':args.repeats,'modes':modes,'seed':1107,'batch':32,
  'python':platform.python_version(),'numpy':np.__version__,'onnx':onnx.__version__,
  'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
  'input_hashes':{name:hashlib.sha256((ROOT/'models'/name).read_bytes()).hexdigest() for name in ['digits_b32.onnx','test_data.npz','weights.npz']},
  'cpu_reference_recomputed_max_delta':cpu_delta,'validation':{},'orders':[],'timed_outputs_verified':0}
 check(acl.init(),'init');check(acl.rt.set_device(0),'set device')
 ctx,ret=acl.rt.create_context(0);check(ret,'context')
 mode,ret=acl.rt.get_run_mode();check(ret,'run mode');assert mode==0
 meta['run_mode']=mode;meta['soc']=acl.get_soc_name()
 models={};memory=datasets=None
 try:
  memory=Memory();datasets=Datasets(memory)
  def request(model,payload):
   t0=time.perf_counter_ns()
   check(acl.rt.memcpy(memory.input,8192,acl.util.bytes_to_ptr(payload),8192,3),'copy')
   check(acl.mdl.execute(model.mid,datasets.input,datasets.output),'execute')
   arr=np.frombuffer(acl.util.ptr_to_bytes(memory.output,1280),np.float32).reshape(32,10).copy()
   return arr,(time.perf_counter_ns()-t0)/1000
  refs={};saved={'labels':y,'cpu_reference':cpu}
  for name in modes:
   models[name]=Model(name);outputs=[];refs[name]=[]
   for i,payload in enumerate(blocks):
    arr,_=request(models[name],payload);assert np.isfinite(arr).all()
    refs[name].append(arr.copy());outputs.append(arr[:valid[i]])
   logits=np.concatenate(outputs);error=logits-cpu
   meta['validation'][name]={'samples':len(y),'correct':int(np.sum(logits.argmax(1)==y)),
    'cpu_prediction_agreement':float(np.mean(logits.argmax(1)==cpu.argmax(1))),
    'max_abs_error':float(np.max(np.abs(error))),'mean_abs_error':float(np.mean(np.abs(error))),
    'rmse':float(np.sqrt(np.mean(error.astype(np.float64)**2))),
    'om_sha256':compiled['modes'][name]['om_sha256']}
   saved[name]=logits
   for j in range(60):
    arr,_=request(models[name],blocks[j%len(blocks)]);assert np.array_equal(arr,refs[name][j%len(blocks)])
  np.savez(out/'validation_outputs.npz',**saved)
  rng=random.Random(1107)
  with (out/'requests.csv').open('w',newline='') as f:
   writer=csv.writer(f);writer.writerow(['round','mode','sample','input_index','complete_us'])
   for r in range(args.rounds):
    order=modes.copy();rng.shuffle(order);meta['orders'].append(order)
    for name in order:
     for j in range(args.repeats):
      i=j%len(blocks);arr,elapsed=request(models[name],blocks[i])
      assert np.isfinite(arr).all() and np.array_equal(arr,refs[name][i])
      writer.writerow([r,name,j,i,elapsed]);meta['timed_outputs_verified']+=1
     f.flush()
    print(f'round {r+1}/{args.rounds} complete',flush=True)
  meta['rows']=args.rounds*args.repeats*len(modes)
  (out/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
  print(json.dumps({'rows':meta['rows'],'validation':meta['validation']},indent=2),flush=True)
 finally:
  if datasets is not None:datasets.close()
  if memory is not None:memory.close()
  for model in models.values():model.close()
  check(acl.rt.destroy_context(ctx),'destroy context');check(acl.rt.reset_device(0),'reset device');check(acl.finalize(),'finalize')
if __name__=='__main__':main()
