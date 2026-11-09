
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
 data=list(csv.DictReader((ROOT/'measurements/raw.csv').open()))
 run=json.loads((ROOT/'measurements/run.json').read_text())
 assert len(data)==run['rows']==135
 assert hashlib.sha256((ROOT/'src/bench.c').read_bytes()).hexdigest()==run['source_sha256']
 assert not (ROOT/'measurements/ubsan.stderr.txt').read_text()
 groups=defaultdict(list);lookup={}
 for r in data:
  n=int(r['n']);elements=int(r['elements']);wall=int(r['wall_ns']);cpu=int(r['cpu_ns'])
  assert elements==n*n*int(r['passes']) and r['correct']=='True'
  assert int(r['cpu_before'])==int(r['cpu_after'])==4 and int(r['numa_node'])==0
  assert int(r['pages_per_check'])==n*n*8//4096 and int(r['page_checks'])==2
  assert 0<cpu<=wall and int(r['major_faults'])==0
  value=(wall/elements,cpu/elements,cpu/wall)
  groups[n,r['policy']].append(value);lookup[n,r['policy'],int(r['round'])]=value
 summary={'rows':135,'rounds':9,'page_checks':270,'cpu':4,'node':0,'shared_load':True,
   'minor_faults':sum(int(r['minor_faults']) for r in data),'major_faults':sum(int(r['major_faults']) for r in data),
   'involuntary_switches':sum(int(r['involuntary_switches']) for r in data),'groups':[]}
 table='| N | 路径 | 墙钟 ns/元素 p50 | CPU ns/元素 p50 | 墙钟最小–最大 | CPU占比 p50 | 墙钟配对加速 | CPU配对加速 |\n| ---: | --- | ---: | ---: | --- | ---: | ---: | ---: |\n'
 for n in run['sizes']:
  for policy in run['policies']:
   values=groups[n,policy];assert len(values)==9
   w=[v[0] for v in values];c=[v[1] for v in values];share=[v[2] for v in values]
   wr=[lookup[n,'read_contiguous',r][0]/lookup[n,policy,r][0] for r in range(9)]
   cr=[lookup[n,'read_contiguous',r][1]/lookup[n,policy,r][1] for r in range(9)]
   s={'n':n,'policy':policy,'wall_ns_per_element_p50':statistics.median(w),'cpu_ns_per_element_p50':statistics.median(c),
      'wall_min':min(w),'wall_max':max(w),'cpu_min':min(c),'cpu_max':max(c),
      'cpu_share_p50':statistics.median(share),'paired_wall_speedup':statistics.median(wr),'paired_cpu_speedup':statistics.median(cr),
      'paired_wall_speedup_min':min(wr),'paired_wall_speedup_max':max(wr),
      'paired_cpu_speedup_min':min(cr),'paired_cpu_speedup_max':max(cr)}
   summary['groups'].append(s)
   table+=f"| {n} | {policy} | {s['wall_ns_per_element_p50']:.3f} | {s['cpu_ns_per_element_p50']:.3f} | {min(w):.3f}–{max(w):.3f} | {statistics.median(share):.1%} | {s['paired_wall_speedup']:.2f}x | {s['paired_cpu_speedup']:.2f}x |\n"
 emit(summary,table,args.check)
if __name__=='__main__':main()
