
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
 data=list(csv.DictReader((ROOT/'measurements/raw.csv').open()))
 run=json.loads((ROOT/'measurements/run.json').read_text())
 assert len(data)==run['rows']==90
 assert hashlib.sha256((ROOT/'src/bench.c').read_bytes()).hexdigest()==run['source_sha256']
 assert not (ROOT/'measurements/ubsan.stderr.txt').read_text()
 groups=defaultdict(list);by_round={}
 for row in data:
  mib,k,r=int(row['mib']),int(row['chains']),int(row['round'])
  assert int(row['cpu_before'])==int(row['cpu_after'])==4 and int(row['numa_node'])==0
  assert int(row['node_bytes'])==128 and int(row['page_checks'])==2 and row['checksum_ok']=='True'
  assert int(row['pages_per_check'])==mib*256
  assert int(row['major_faults'])==0
  assert int(row['loads'])==mib*1024*1024//128*int(row['passes'])
  value=int(row['elapsed_ns'])/int(row['loads'])
  assert abs(value-float(row['ns_per_load']))<1e-8
  groups[mib,k].append(value);by_round[mib,k,r]=value
 summary={'rows':90,'rounds':9,'cpu':4,'numa_node':0,'node_bytes':128,
  'page_checks':180,'timed_major_faults':sum(int(x['major_faults']) for x in data),
  'timed_minor_faults':sum(int(x['minor_faults']) for x in data),
  'involuntary_switches':sum(int(x['involuntary_switches']) for x in data),'groups':[]}
 table='| 工作集 / MiB | 独立链 | ns/load 中位数 | 最小值 | 最大值 | 随机读取 / Mload/s | 相对单链加速 |\n| ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n'
 for mib in [8,128]:
  base=statistics.median(groups[mib,1])
  for k in [1,2,4,8,16]:
   v=groups[mib,k];assert len(v)==9
   med=statistics.median(v);ratios=[by_round[mib,1,r]/by_round[mib,k,r] for r in range(9)]
   s={'mib':mib,'chains':k,'median_ns_per_load':med,'min_ns_per_load':min(v),'max_ns_per_load':max(v),
      'million_loads_per_second':1000/med,'speedup_from_medians':base/med,
      'paired_round_speedup_median':statistics.median(ratios),'paired_round_speedup_min':min(ratios),'paired_round_speedup_max':max(ratios)}
   summary['groups'].append(s)
   table+=f"| {mib} | {k} | {med:.3f} | {min(v):.3f} | {max(v):.3f} | {1000/med:.3f} | {base/med:.2f}x |\n"
 emit(summary,table,args.check)
if __name__=='__main__':main()
