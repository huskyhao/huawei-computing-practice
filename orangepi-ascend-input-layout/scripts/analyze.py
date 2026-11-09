
import argparse,csv,hashlib,json,math,statistics
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def pct(values,q):
 v=sorted(values);i=(len(v)-1)*q;lo=int(i);hi=min(lo+1,len(v)-1)
 return v[lo]+(v[hi]-v[lo])*(i-lo)
def emit(summary,table,check):
 text=json.dumps(summary,ensure_ascii=False,indent=2)+'\n'
 if check:
  assert (ROOT/'measurements/summary.json').read_text(encoding='utf-8')==text,'Summary differs from raw data'
  assert (ROOT/'measurements/table.md').read_text(encoding='utf-8')==table,'Table differs from raw data'
 else:
  (ROOT/'measurements/summary.json').write_text(text,encoding='utf-8')
  (ROOT/'measurements/table.md').write_text(table,encoding='utf-8')
 print(json.dumps(summary,ensure_ascii=False,indent=2))

def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
 data=list(csv.DictReader((ROOT/'measurements/formal/requests.csv').open()))
 run=json.loads((ROOT/'measurements/formal/run.json').read_text())
 assert run['rows']==run['timed_outputs_verified']==len(data)==43200
 assert hashlib.sha256((ROOT/'scripts/benchmark.py').read_bytes()).hexdigest()==run['script_sha256']
 groups=defaultdict(list);rounds=defaultdict(list)
 stages=['pack_us','copy_us','execute_us','output_us','total_us']
 for row in data:
  v={k:float(row[k]) for k in stages}
  assert all(math.isfinite(x) and x>=0 for x in v.values())
  assert abs(sum(v[k] for k in stages[:-1])-v['total_us'])<1e-6
  groups[row['policy']].append(v);rounds[(row['policy'],int(row['round']))].append(v['total_us'])
 summary={'rows':len(data),'rounds':9,'input_bytes':8192,'policies':{},'paired_round_speedups':{},
          'validation':run['validation'],'negative_control':run['negative_control'],'timer_pair_median_us':run['timer_pair_median_us']}
 table='| 输入路径 | 记录数 | 打包 p50 / us | 拷贝 p50 / us | 执行 p50 / us | 总时延 p50 / us | 总时延 p95 / us |\n| --- | ---: | ---: | ---: | ---: | ---: | ---: |\n'
 for policy in run['policies']:
  values=groups[policy];assert len(values)==10800
  s={'rows':len(values)}
  for key in stages:
   nums=[x[key] for x in values];s[key]={'mean':statistics.mean(nums),'p50':statistics.median(nums),'p95':pct(nums,.95)}
  s['round_mean_us']=[statistics.mean(rounds[policy,r]) for r in range(9)]
  assert all(len(rounds[policy,r])==1200 for r in range(9))
  summary['policies'][policy]=s
  v=run['validation'][policy]
  assert v['bitwise_equal_to_baseline'] and v['correct']==352 and v['samples']==360 and v['cpu_prediction_agreement']==1
  table+=f"| {policy} | {len(values)} | {s['pack_us']['p50']:.3f} | {s['copy_us']['p50']:.3f} | {s['execute_us']['p50']:.3f} | {s['total_us']['p50']:.3f} | {s['total_us']['p95']:.3f} |\n"
 for layout in ['c','strided']:
  ratios=[statistics.mean(rounds[layout+'_bytes',r])/statistics.mean(rounds[layout+'_pointer',r]) for r in range(9)]
  summary['paired_round_speedups'][layout]={'median':statistics.median(ratios),'min':min(ratios),'max':max(ratios),'per_round':ratios}
 assert run['negative_control']['different_logits']==320
 emit(summary,table,args.check)
if __name__=='__main__':main()
