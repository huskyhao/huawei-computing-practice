
import argparse,csv,hashlib,json,math,re,statistics
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def pct(v,q):
 v=sorted(v);i=(len(v)-1)*q;lo=int(i);hi=min(lo+1,len(v)-1);return v[lo]+(v[hi]-v[lo])*(i-lo)
def emit(summary,table,check):
 text=json.dumps(summary,ensure_ascii=False,indent=2)+'\n'
 if check:
  assert (ROOT/'measurements/summary.json').read_text(encoding='utf-8')==text
  assert (ROOT/'measurements/table.md').read_text(encoding='utf-8')==table
 else:
  (ROOT/'measurements/summary.json').write_text(text,encoding='utf-8')
  (ROOT/'measurements/table.md').write_text(table,encoding='utf-8')
 print(json.dumps(summary,ensure_ascii=True,indent=2))

def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
 data=list(csv.DictReader((ROOT/'measurements/formal/requests.csv').open()))
 run=json.loads((ROOT/'measurements/formal/run.json').read_text())
 compiled=json.loads((ROOT/'measurements/compile.json').read_text())
 assert run['rows']==run['timed_outputs_verified']==len(data)==9*1200*len(run['modes'])
 assert run['run_mode']==0 and run['batch']==32
 assert compiled['source_onnx_sha256']==run['input_hashes']['digits_b32.onnx']
 assert hashlib.sha256((ROOT/'scripts/benchmark.py').read_bytes()).hexdigest()==run['script_sha256']
 for name,h in run['input_hashes'].items():
  if (ROOT/'models'/name).is_file():assert hashlib.sha256((ROOT/'models'/name).read_bytes()).hexdigest()==h
 groups=defaultdict(list);rounds=defaultdict(list)
 for r in data:
  value=float(r['complete_us']);assert math.isfinite(value) and value>0
  groups[r['mode']].append(value);rounds[r['mode'],int(r['round'])].append(value)
 summary={'rows':len(data),'rounds':9,'samples':360,'cpu_reference_recomputed_max_delta':run['cpu_reference_recomputed_max_delta'],'modes':{}}
 table='| 精度模式 | 编译状态 | 分类正确数/360 | 最大绝对误差 | RMSE | 完成时延 p50 / us | p95 / us |\n| --- | --- | ---: | ---: | ---: | ---: | ---: |\n'
 for mode,comp in compiled['modes'].items():
  if comp['status']!='compiled':
   summary['modes'][mode]={'status':comp['status'],'error_codes':comp['error_codes']}
   table+=f"| {mode} | {comp['status']} | — | — | — | — | — |\n";continue
  vals=groups[mode];assert len(vals)==10800
  assert all(len(rounds[mode,r])==1200 for r in range(9))
  v=run['validation'][mode];assert v['samples']==360 and 0<=v['correct']<=360 and all(math.isfinite(v[t]) for t in ['max_abs_error','mean_abs_error','rmse'])
  assert v['om_sha256']==comp['om_sha256']
  if (ROOT/'models'/f'{mode}.om').is_file():assert hashlib.sha256((ROOT/'models'/f'{mode}.om').read_bytes()).hexdigest()==v['om_sha256']
  row={'status':'compiled','rows':10800,'p50_us':statistics.median(vals),'p95_us':pct(vals,.95),'mean_us':statistics.mean(vals),
       'round_mean_us':[statistics.mean(rounds[mode,r]) for r in range(9)],**v}
  summary['modes'][mode]=row
  table+=f"| {mode} | compiled | {v['correct']} | {v['max_abs_error']:.8f} | {v['rmse']:.8f} | {row['p50_us']:.3f} | {row['p95_us']:.3f} |\n"
 summary['paired_latency_ratios_vs_allow']={}
 if 'allow_fp32_to_fp16' in run['modes']:
  for mode in run['modes']:
   ratios=[statistics.mean(rounds['allow_fp32_to_fp16',r])/statistics.mean(rounds[mode,r]) for r in range(9)]
   summary['paired_latency_ratios_vs_allow'][mode]={'median':statistics.median(ratios),'min':min(ratios),'max':max(ratios)}
 emit(summary,table,args.check)
if __name__=='__main__':main()
