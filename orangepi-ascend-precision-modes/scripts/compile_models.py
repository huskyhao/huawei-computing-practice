import hashlib,json,re,subprocess,time
from pathlib import Path
import acl
ROOT=Path(__file__).resolve().parents[1]
MODES=['allow_fp32_to_fp16','force_fp32','must_keep_origin_dtype']
def main():
 result_path=ROOT/'measurements/compile.json'
 if result_path.exists():raise SystemExit('Refusing to replace compilation evidence')
 soc=acl.get_soc_name()
 result={'soc':soc,'source_onnx_sha256':hashlib.sha256((ROOT/'models/digits_b32.onnx').read_bytes()).hexdigest(),'modes':{}}
 for mode in MODES:
  assert not (ROOT/'models'/f'{mode}.om').exists()
  command=['atc','--framework=5','--model=models/digits_b32.onnx','--output=models/'+mode,'--soc_version='+soc,
   '--input_format=ND','--input_shape=input:32,64','--precision_mode='+mode,'--log=error']
  (ROOT/'logs'/f'atc_{mode}.command.json').write_text(json.dumps(command,indent=2)+'\n')
  start=time.monotonic()
  try:
   r=subprocess.run(command,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
   output=r.stdout;code=r.returncode
  except subprocess.TimeoutExpired as exc:
   output=str(exc.stdout);code=124
  (ROOT/'logs'/f'atc_{mode}.log').write_text(output)
  model=ROOT/'models'/f'{mode}.om'
  ok=code==0 and model.is_file()
  result['modes'][mode]={'status':'compiled' if ok else 'unsupported_or_failed','returncode':code,
    'compile_seconds':time.monotonic()-start,'error_codes':sorted(set(re.findall(r'\b(?:E[AZ0-9]\d{4}|E\d{5})\b',output))),
    'om_sha256':hashlib.sha256(model.read_bytes()).hexdigest() if ok else None}
  result_path.write_text(json.dumps(result,indent=2)+'\n')
  print(mode+': '+result['modes'][mode]['status'],flush=True)
 assert any(v['status']=='compiled' for v in result['modes'].values()),'No usable model'
if __name__=='__main__':main()
