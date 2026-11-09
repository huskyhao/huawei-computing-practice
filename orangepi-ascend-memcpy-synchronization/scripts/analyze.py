import argparse,csv,hashlib,json,math,statistics
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def pct(v,q):
 v=sorted(v);i=(len(v)-1)*q;lo=int(i);hi=min(lo+1,len(v)-1)
 return v[lo]+(v[hi]-v[lo])*(i-lo)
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
 data=list(csv.DictReader((ROOT/'measurements/formal/windows.csv').open()))
 run=json.loads((ROOT/'measurements/formal/run.json').read_text())
 assert len(data)==run['rows']==run['verified_windows']==1296
 assert run['copy_calls']==20736 and run['run_mode']==0 and run['allocation_alignment_64']
 assert hashlib.sha256((ROOT/'scripts/benchmark.py').read_bytes()).hexdigest()==run['script_sha256']
 groups=defaultdict(list);rounds=defaultdict(list)
 for r in data:
  size=int(r['size_bytes']);policy=r['policy'];complete=float(r['complete_us']);submit=float(r['submit_phase_us']);wait=float(r['final_wait_us'])
  assert int(r['copies'])==16 and complete>0 and submit>=0 and wait>=0
  assert abs(submit+wait-complete)<1e-6 and all(math.isfinite(v) for v in [complete,submit,wait])
  groups[size,policy].append((complete/16,submit/16,wait));rounds[size,policy,int(r['round'])].append(complete/16)
 summary={'rows':len(data),'copy_calls':20736,'verified_windows':1296,'rounds':9,'groups':[]}
 table='| 字节数 | 路径 | 完成耗时 p50 / us每次 | 完成耗时 p95 | 循环阶段 p50 / us每次 | 最后等待 p50 / us每窗口 | 相对同步加速 |\n| ---: | --- | ---: | ---: | ---: | ---: | ---: |\n'
 for size in run['sizes']:
  for policy in run['policies']:
   rows=groups[size,policy];assert len(rows)==108
   done=[v[0] for v in rows];submit=[v[1] for v in rows];wait=[v[2] for v in rows]
   ratios=[]
   for r in range(9):
    assert len(rounds[size,policy,r])==12
    ratios.append(statistics.mean(rounds[size,'sync',r])/statistics.mean(rounds[size,policy,r]))
   s={'bytes':size,'policy':policy,'windows':108,'complete_us_per_copy_p50':statistics.median(done),
      'complete_us_per_copy_p95':pct(done,.95),'submit_us_per_copy_p50':statistics.median(submit),
      'final_wait_us_per_window_p50':statistics.median(wait),'complete_mean':statistics.mean(done),
      'round_mean': [statistics.mean(rounds[size,policy,r]) for r in range(9)],
      'paired_speedup_median':statistics.median(ratios),'paired_speedup_min':min(ratios),'paired_speedup_max':max(ratios)}
   summary['groups'].append(s)
   table+=f"| {size} | {policy} | {s['complete_us_per_copy_p50']:.3f} | {s['complete_us_per_copy_p95']:.3f} | {s['submit_us_per_copy_p50']:.3f} | {s['final_wait_us_per_window_p50']:.3f} | {s['paired_speedup_median']:.2f}x |\n"
 emit(summary,table,args.check)
if __name__=='__main__':main()
