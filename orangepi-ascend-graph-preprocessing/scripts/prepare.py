import argparse,hashlib,json,shutil
from pathlib import Path
import numpy as np
import onnx
from onnx import TensorProto,helper,numpy_helper
from onnx.reference import ReferenceEvaluator
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--baseline',required=True);args=p.parse_args();base=Path(args.baseline)
 assert not (ROOT/'measurements/prepare.json').exists()
 for name in ['weights.npz','test_data.npz']:
  dst=ROOT/'models'/name;assert not dst.exists();shutil.copyfile(base/name,dst)
 with np.load(ROOT/'models/test_data.npz') as d:x=d['x'];y=d['y']
 raw=(x*16).astype(np.uint8)
 assert raw.min()>=0 and raw.max()<=16
 assert np.array_equal(raw.astype(np.float32)*np.float32(1/16),x)
 original=onnx.load(str(base/'digits_b32.onnx'))
 with np.load(ROOT/'models/weights.npz') as d:w={key:d[key] for key in d.files}
 initializers={t.name:numpy_helper.to_array(t) for t in original.graph.initializer}
 for key,value in w.items():assert np.array_equal(initializers[key],value)
 float_model=ROOT/'models/normalized_f32.onnx';assert not float_model.exists();onnx.save(original,float_model)
 model=onnx.ModelProto();model.CopyFrom(original)
 for node in model.graph.node:
  for i,name in enumerate(node.input):
   if name=='input':node.input[i]='normalized_input'
 model.graph.input[0].type.tensor_type.elem_type=TensorProto.UINT8
 nodes=[helper.make_node('Cast',['input'],['cast_f32'],to=TensorProto.FLOAT),
        helper.make_node('Mul',['cast_f32','scale'],['normalized_input'])]
 nodes+=list(model.graph.node);del model.graph.node[:];model.graph.node.extend(nodes)
 model.graph.initializer.append(numpy_helper.from_array(np.array(1/16,dtype=np.float32),'scale'))
 onnx.checker.check_model(model)
 u8_model=ROOT/'models/graph_u8.onnx';assert not u8_model.exists();onnx.save(model,u8_model)
 ef=ReferenceEvaluator(original);eu=ReferenceEvaluator(model);max_delta=0.0
 for off in range(0,len(x),32):
  n=min(32,len(x)-off);f=np.zeros((32,64),np.float32);u=np.zeros((32,64),np.uint8);f[:n]=x[off:off+n];u[:n]=raw[off:off+n]
  rf=ef.run(None,{'input':f})[0];ru=eu.run(None,{'input':u})[0]
  assert np.array_equal(rf,ru);max_delta=max(max_delta,float(np.max(np.abs(rf-ru))))
 meta={'samples':len(y),'raw_min':int(raw.min()),'raw_max':int(raw.max()),'batch':32,'normalization_roundtrip_exact':True,'onnx_reference_bitwise_equal':True,'onnx_reference_max_delta':max_delta,'numpy':np.__version__,'onnx':onnx.__version__,'input_bytes':{'normalized_f32':8192,'graph_u8':2048},'source_hashes':{n:hashlib.sha256((ROOT/'models'/n).read_bytes()).hexdigest() for n in ['weights.npz','test_data.npz','normalized_f32.onnx','graph_u8.onnx']}}
 (ROOT/'measurements/prepare.json').write_text(json.dumps(meta,indent=2)+'\n')
 print(json.dumps(meta),flush=True)
if __name__=='__main__':main()
