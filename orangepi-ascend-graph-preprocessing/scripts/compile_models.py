import hashlib,json,re,subprocess,time
from pathlib import Path
import acl
ROOT=Path(__file__).resolve().parents[1]
def main():
 dst=ROOT/'measurements/compile.json';assert not dst.exists()
 meta={'soc':acl.get_soc_name(),'precision_mode':'must_keep_origin_dtype','models':{}}
 for name in ['normalized_f32','graph_u8']:
  source=ROOT/'models'/f'{name}.onnx';model=ROOT/'models'/f'{name}.om';assert not model.exists()
  cmd=['atc','--framework=5','--model=models/'+name+'.onnx','--output=models/'+name,'--soc_version='+meta['soc'],'--input_format=ND','--input_shape=input:32,64','--precision_mode='+meta['precision_mode'],'--log=error']
  (ROOT/'logs'/f'{name}.command.json').write_text(json.dumps(cmd,indent=2)+'\n')
  start=time.monotonic()
  try:
   r=subprocess.run(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=240);output=r.stdout;code=r.returncode
  except subprocess.TimeoutExpired as exc:output=str(exc.stdout);code=124
  (ROOT/'logs'/f'{name}.atc.log').write_text(output)
  ok=code==0 and model.is_file()
  meta['models'][name]={'status':'compiled' if ok else 'failed','returncode':code,'compile_seconds':time.monotonic()-start,'source_onnx_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'om_sha256':hashlib.sha256(model.read_bytes()).hexdigest() if ok else None,'error_codes':sorted(set(re.findall(r'\bE[A-Z0-9]\d{4}\b',output)))}
  dst.write_text(json.dumps(meta,indent=2)+'\n');print(name+': '+meta['models'][name]['status'],flush=True)
 assert all(v['status']=='compiled' for v in meta['models'].values())
if __name__=='__main__':main()
