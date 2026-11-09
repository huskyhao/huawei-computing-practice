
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
 data=list(csv.DictReader((ROOT/'measurements/raw.csv').open()))
 run=json.loads((ROOT/'measurements/run.json').read_text())
 assert len(data)==run['rows']==81
 assert hashlib.sha256((ROOT/'src/bench.c').read_bytes()).hexdigest()==run['source_sha256']
 assert not (ROOT/'measurements/ubsan.stderr.txt').read_text()
 asm=(ROOT/'measurements/kernels.s').read_text()
 forms={}
 for mode in ['relaxed','acq_rel','seq_cst']:
  match=re.search(r'^increment_'+mode+r':\n(.*?)^\s*\.size\s+increment_'+mode+r',',asm,re.M|re.S);assert match
  forms[mode]=sorted(set(re.findall(r'\b(?:stadd|ldadd[a-z]*)\b',match.group(1))))
  assert forms[mode],mode
 groups=defaultdict(list);lookup={}
 for r in data:
  n=int(r['threads']);ops=int(r['operations']);wall=int(r['elapsed_ns'])
  assert ops==int(r['iterations_per_thread'])*n==int(r['counter'])
  assert r['correct']==r['lock_free']=='True'
  assert int(r['controller_cpu'])==12 and int(r['first_worker_cpu'])==4 and int(r['numa_node'])==0 and int(r['page_checks'])==2
  assert int(r['major_faults'])==0 and 0<int(r['cpu_sum_ns'])<=wall*n
  v=wall/ops;groups[n,r['policy']].append((v,int(r['start_skew_ns'])/1000,int(r['cpu_sum_ns'])/(wall*n)))
  lookup[n,r['policy'],int(r['round'])]=v
 summary={'rows':81,'rounds':9,'page_checks':162,'rmw_forms':forms,
   'minor_faults':sum(int(r['minor_faults']) for r in data),'major_faults':sum(int(r['major_faults']) for r in data),
   'involuntary_switches':sum(int(r['involuntary_switches']) for r in data),'groups':[]}
 table='| 线程 | 内存序 | 摊销 ns/op p50 | 最小–最大 | Mops/s | 相对 seq_cst 配对加速 | 启动偏差 p50 / us |\n| ---: | --- | ---: | --- | ---: | ---: | ---: |\n'
 for n in [1,2,4]:
  for mode in ['relaxed','acq_rel','seq_cst']:
   values=groups[n,mode];assert len(values)==9
   v=[x[0] for x in values];ratio=[lookup[n,'seq_cst',r]/lookup[n,mode,r] for r in range(9)]
   row={'threads':n,'mode':mode,'p50_ns_per_op':statistics.median(v),'min_ns_per_op':min(v),'max_ns_per_op':max(v),
        'million_ops_per_second':1000/statistics.median(v),'paired_speedup_vs_seq_cst':statistics.median(ratio),
        'paired_speedup_min':min(ratio),'paired_speedup_max':max(ratio),'start_skew_us_p50':statistics.median([x[1] for x in values]),
        'mean_worker_cpu_share_p50':statistics.median([x[2] for x in values])}
   summary['groups'].append(row)
   table+=f"| {n} | {mode} | {row['p50_ns_per_op']:.3f} | {min(v):.3f}–{max(v):.3f} | {1000/statistics.median(v):.3f} | {row['paired_speedup_vs_seq_cst']:.3f}x | {row['start_skew_us_p50']:.3f} |\n"
 emit(summary,table,args.check)
if __name__=='__main__':main()
