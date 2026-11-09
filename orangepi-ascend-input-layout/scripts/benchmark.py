"""Four correct input-layout policies and an untimed negative control. ACL_DEVICE only."""
import argparse,csv,hashlib,json,platform,random,time
from pathlib import Path
import acl
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
POLICIES=('c_bytes','c_pointer','strided_bytes','strided_pointer')
def check(ret,op):
    if ret:raise RuntimeError(f'{op}: ACL error {ret}')

class Model:
    def __init__(self):
        self.mid = self.desc = None
        try:
            self.mid, ret = acl.mdl.load_from_file(str(ROOT / "models/digits_b32.om"))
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
    parser=argparse.ArgumentParser()
    parser.add_argument('--rounds',type=int,default=9)
    parser.add_argument('--repeats',type=int,default=1200)
    parser.add_argument('--label',default='formal')
    args=parser.parse_args()
    outdir=ROOT/'measurements'/args.label
    outdir.mkdir(parents=True,exist_ok=False)
    with np.load(ROOT/'models/test_data.npz') as data:
        x=data['x'].astype(np.float32);y=data['y'];cpu_ref=data['reference_logits']
    blocks=[];views=[];valid=[]
    for off in range(0,len(x),32):
        n=min(32,len(x)-off)
        block=np.zeros((32,64),np.float32);block[:n]=x[off:off+n]
        backing=np.full((32,128),-777.0,np.float32);backing[:,::2]=block
        view=backing[:,::2]
        assert np.array_equal(view,block) and not view.flags.c_contiguous
        blocks.append(block);views.append(view);valid.append(n)
    metadata={'rounds':args.rounds,'repeats':args.repeats,'seed':731,
       'python':platform.python_version(),'numpy':np.__version__,'batch':32,
       'input_bytes':8192,'output_bytes':1280,'c_strides':list(blocks[0].strides),
       'strided_strides':list(views[0].strides),'policies':list(POLICIES),
       'model_sha256':hashlib.sha256((ROOT/'models/digits_b32.om').read_bytes()).hexdigest(),
       'data_sha256':hashlib.sha256((ROOT/'models/test_data.npz').read_bytes()).hexdigest(),
       'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
       'validation':{},'round_orders':[]}
    check(acl.init(),'init');check(acl.rt.set_device(0),'set_device')
    context,ret=acl.rt.create_context(0);check(ret,'create_context')
    mode,ret=acl.rt.get_run_mode();check(ret,'get_run_mode')
    assert mode==0,f'Expected ACL_DEVICE=0, got {mode}'
    metadata['run_mode']=mode;metadata['soc']=acl.get_soc_name()
    model=memory=datasets=None
    try:
        model=Model();memory=Memory();datasets=Datasets(memory)
        def once(policy,index,unsafe=False):
            source=views[index] if policy.startswith('strided') else blocks[index]
            t0=time.perf_counter_ns()
            if unsafe:
                owner=source
                pointer=int(owner.ctypes.data)
            elif policy.endswith('bytes'):
                owner=source.tobytes(order='C')
                pointer=acl.util.bytes_to_ptr(owner)
            else:
                owner=np.ascontiguousarray(source,dtype=np.float32)
                assert owner.flags.c_contiguous and owner.nbytes==8192
                pointer=int(owner.ctypes.data)
            t1=time.perf_counter_ns()
            check(acl.rt.memcpy(memory.input,8192,pointer,8192,3),'memcpy D2D')
            t2=time.perf_counter_ns()
            check(acl.mdl.execute(model.mid,datasets.input,datasets.output),'execute')
            t3=time.perf_counter_ns()
            output=np.frombuffer(acl.util.ptr_to_bytes(memory.output,1280),dtype=np.float32).reshape(32,10).copy()
            t4=time.perf_counter_ns()
            return output,[(t1-t0)/1000,(t2-t1)/1000,(t3-t2)/1000,(t4-t3)/1000,(t4-t0)/1000]
        references=[];saved={}
        for policy in POLICIES:
            outputs=[]
            for i in range(len(blocks)):
                output,_=once(policy,i)
                assert np.isfinite(output).all()
                if policy==POLICIES[0]:references.append(output.copy())
                assert np.array_equal(output,references[i]),f'Logit mismatch: {policy}, block {i}'
                outputs.append(output[:valid[i]])
            logits=np.concatenate(outputs)
            err=float(np.max(np.abs(logits-cpu_ref)))
            agreement=float(np.mean(logits.argmax(axis=1)==cpu_ref.argmax(axis=1)))
            accuracy=int(np.sum(logits.argmax(axis=1)==y))
            assert agreement==1.0 and accuracy>=int(.95*len(y))
            metadata['validation'][policy]={'correct':accuracy,'samples':len(y),'bitwise_equal_to_baseline':True,'max_abs_cpu_logit_error':err,'cpu_prediction_agreement':agreement}
            saved[policy]=np.stack([once(policy,i)[0] for i in range(len(blocks))])
        bad,_=once('strided_pointer',0,unsafe=True)
        assert np.isfinite(bad).all()
        assert not np.array_equal(bad,references[0]),'Negative control did not detect bad input'
        metadata['negative_control']={'incorrect_raw_stride_pointer_rejected':True,'different_logits':int(np.count_nonzero(bad!=references[0])),'max_abs_logit_error':float(np.max(np.abs(bad-references[0])))}
        saved['unsafe_strided_pointer']=bad
        np.savez(outdir/'validation_outputs.npz',**saved)
        for policy in POLICIES:
            for i in range(60):once(policy,i%len(blocks))
        clock=[]
        for _ in range(10000):
            t=time.perf_counter_ns();clock.append((time.perf_counter_ns()-t)/1000)
        metadata['timer_pair_median_us']=float(np.median(clock))
        rng=random.Random(731)
        with (outdir/'requests.csv').open('w',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['round','policy','sample','input_index','pack_us','copy_us','execute_us','output_us','total_us'])
            for round_id in range(args.rounds):
                order=list(POLICIES);rng.shuffle(order);metadata['round_orders'].append(order)
                for policy in order:
                    for sample in range(args.repeats):
                        i=sample%len(blocks);output,times=once(policy,i)
                        assert np.isfinite(output).all() and np.array_equal(output,references[i])
                        writer.writerow([round_id,policy,sample,i,*times])
                    f.flush()
                print(f'round {round_id+1}/{args.rounds} complete',flush=True)
        metadata['rows']=args.rounds*args.repeats*len(POLICIES)
        metadata['timed_outputs_verified']=metadata['rows']
        (outdir/'run.json').write_text(json.dumps(metadata,indent=2)+'\n')
        print(json.dumps({'rows':metadata['rows'],'validation':metadata['validation'],'negative_control':metadata['negative_control']},indent=2),flush=True)
    finally:
        if datasets is not None:datasets.close()
        if memory is not None:memory.close()
        if model is not None:model.close()
        check(acl.rt.destroy_context(context),'destroy_context');check(acl.rt.reset_device(0),'reset_device');check(acl.finalize(),'finalize')
if __name__=='__main__':main()
