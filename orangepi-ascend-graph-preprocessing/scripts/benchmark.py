"""CPU preprocessing versus graph preprocessing from the same raw uint8 batch."""
import argparse,csv,hashlib,json,platform,random,time
from pathlib import Path
import acl
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
METHODS=('cpu_normalize','graph_u8','prepacked_f32')
MODEL_FOR={'cpu_normalize':'normalized_f32','graph_u8':'graph_u8','prepacked_f32':'normalized_f32'}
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
            self.input_size = 2048 if mode == "graph_u8" else 8192
            assert acl.mdl.get_input_size_by_index(self.desc, 0) == self.input_size
            assert acl.mdl.get_output_size_by_index(self.desc, 0) == 1280
            assert acl.mdl.get_input_data_type(self.desc, 0) == (4 if mode == "graph_u8" else 0)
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
    def __init__(self, memory, input_size):
        self.input = self.output = None
        self.buffers = []
        try:
            for attr, size in (("input", input_size), ("output", 1280)):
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
 p=argparse.ArgumentParser();p.add_argument('--label',default='formal');p.add_argument('--rounds',type=int,default=9);p.add_argument('--repeats',type=int,default=900);args=p.parse_args()
 out=ROOT/'measurements'/args.label;out.mkdir(parents=True,exist_ok=False)
 prep=json.loads((ROOT/'measurements/prepare.json').read_text());compiled=json.loads((ROOT/'measurements/compile.json').read_text())
 assert all(v['status']=='compiled' for v in compiled['models'].values())
 for name,digest in prep['source_hashes'].items():assert hashlib.sha256((ROOT/'models'/name).read_bytes()).hexdigest()==digest
 with np.load(ROOT/'models/test_data.npz') as d:x=d['x'];y=d['y'];recorded_cpu=d['reference_logits']
 with np.load(ROOT/'models/weights.npz') as d:w={name:d[name] for name in d.files}
 cpu=np.maximum(x@w['w1']+w['b1'],0)@w['w2']+w['b2'];assert np.array_equal(cpu,recorded_cpu)
 raw=(x*16).astype(np.uint8);assert np.array_equal(raw.astype(np.float32)*np.float32(1/16),x)
 blocks=[];packed=[];valid=[]
 for off in range(0,len(x),32):
  n=min(32,len(x)-off);u=np.zeros((32,64),np.uint8);u[:n]=raw[off:off+n];blocks.append(u);packed.append((u.astype(np.float32)*np.float32(1/16)).tobytes());valid.append(n)
 meta={'rounds':args.rounds,'repeats':args.repeats,'methods':list(METHODS),'seed':1109,'warmup_requests':60,'batch':32,'python':platform.python_version(),'numpy':np.__version__,'orders':[],'validation':{},'timed_outputs_verified':0,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'source_hashes':prep['source_hashes'],'precision_mode':compiled['precision_mode']}
 check(acl.init(),'init');check(acl.rt.set_device(0),'device')
 ctx,ret=acl.rt.create_context(0);check(ret,'context');run_mode,ret=acl.rt.get_run_mode();check(ret,'mode');assert run_mode==0
 meta.update(run_mode=run_mode,soc=acl.get_soc_name())
 memory=None;models={};datasets={}
 try:
  memory=Memory()
  for name in ['normalized_f32','graph_u8']:
   models[name]=Model(name);datasets[name]=Datasets(memory,models[name].input_size)
  def request(method,i):
   model_name=MODEL_FOR[method];model=models[model_name];ds=datasets[model_name]
   t0=time.perf_counter_ns()
   if method=='cpu_normalize':payload=(blocks[i].astype(np.float32)*np.float32(1/16)).tobytes()
   elif method=='graph_u8':payload=blocks[i].tobytes()
   else:payload=packed[i]
   t1=time.perf_counter_ns()
   assert len(payload)==model.input_size
   check(acl.rt.memcpy(memory.input,8192,acl.util.bytes_to_ptr(payload),model.input_size,3),'input copy');t2=time.perf_counter_ns()
   check(acl.mdl.execute(model.mid,ds.input,ds.output),'execute');t3=time.perf_counter_ns()
   arr=np.frombuffer(acl.util.ptr_to_bytes(memory.output,1280),np.float32).reshape(32,10).copy();t4=time.perf_counter_ns()
   return arr,[(t1-t0)/1000,(t2-t1)/1000,(t3-t2)/1000,(t4-t3)/1000,(t4-t0)/1000]
  refs={};saved={'labels':y,'cpu_reference':cpu}
  for method in METHODS:
   refs[method]=[];outs=[]
   for i in range(len(blocks)):
    arr,_=request(method,i);assert np.isfinite(arr).all();refs[method].append(arr.copy());outs.append(arr[:valid[i]])
   logits=np.concatenate(outs);error=logits-cpu;saved[method]=logits
   meta['validation'][method]={'samples':len(y),'correct':int(np.sum(logits.argmax(1)==y)),'cpu_prediction_agreement':float(np.mean(logits.argmax(1)==cpu.argmax(1))),'max_abs_error':float(np.max(np.abs(error))),'rmse':float(np.sqrt(np.mean(error.astype(np.float64)**2))),'input_bytes':models[MODEL_FOR[method]].input_size,'om_sha256':compiled['models'][MODEL_FOR[method]]['om_sha256']}
   for j in range(60):
    i=j%len(blocks);arr,_=request(method,i);assert np.array_equal(arr,refs[method][i])
  assert np.array_equal(saved['cpu_normalize'],saved['prepacked_f32'])
  meta['graph_vs_cpu_path_max_abs_delta']=float(np.max(np.abs(saved['graph_u8']-saved['cpu_normalize'])))
  meta['graph_vs_cpu_path_bitwise_equal']=bool(np.array_equal(saved['graph_u8'],saved['cpu_normalize']))
  np.savez(out/'validation_outputs.npz',**saved)
  rng=random.Random(1109)
  with (out/'requests.csv').open('w',newline='') as f:
   writer=csv.writer(f);writer.writerow(['round','method','sample','input_index','prepare_us','input_copy_us','execute_us','output_us','complete_us'])
   for rd in range(args.rounds):
    order=list(METHODS);rng.shuffle(order);meta['orders'].append(order)
    for method in order:
     for j in range(args.repeats):
      i=j%len(blocks);arr,times=request(method,i);assert np.array_equal(arr,refs[method][i])
      writer.writerow([rd,method,j,i,*times]);meta['timed_outputs_verified']+=1
     f.flush()
    print(f'round {rd+1}/{args.rounds} complete',flush=True)
  meta['rows']=meta['timed_outputs_verified'];(out/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
  print(json.dumps({'rows':meta['rows'],'validation':meta['validation'],'graph_path_delta':meta['graph_vs_cpu_path_max_abs_delta']},indent=2),flush=True)
 finally:
  for ds in datasets.values():ds.close()
  if memory is not None:memory.close()
  for m in models.values():m.close()
  check(acl.rt.destroy_context(ctx),'destroy context');check(acl.rt.reset_device(0),'reset device');check(acl.finalize(),'finalize')
if __name__=='__main__':main()
