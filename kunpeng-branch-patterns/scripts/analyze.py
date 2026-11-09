import argparse,csv,hashlib,json,re,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def compute(label="formal"):
 m=json.loads((ROOT/'measurements'/label/'run.json').read_text());rows=list(csv.DictReader((ROOT/'measurements'/label/'raw.csv').open()))
 for name,digest in m['source_hashes'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
 assert len(rows)==m['rows']==m['rounds']*16
 groups={};seen=set();minor=major=switches=pagechecks=0
 for row in rows:
  r={key:(v if key in ['pattern','kernel','correct'] else int(v)) for key,v in row.items()}
  n=r['n'];p=r['pattern'];k=r['kernel'];rd=r['round'];ident=(n,p,k,rd)
  assert n in m['sizes'] and p in m['patterns'] and k in m['kernels'] and 0<=rd<m['rounds']
  assert ident not in seen;seen.add(ident);assert r['correct']=='True'
  assert r['cpu_start']==r['cpu_end']==4 and r['numa_node']==0 and r['page_checks']==2
  assert r['ones']==n//2 and r['elements']==r['passes']*n
  assert r['answer']==r['expected']==(n//2)*(n//2+1)//2*r['passes']
  assert r['elapsed_ns']>0 and r['cpu_ns']>0
  r['wall_ns_per_element']=r['elapsed_ns']/r['elements'];r['cpu_ns_per_element']=r['cpu_ns']/r['elements'];r['cpu_fraction']=r['cpu_ns']/r['elapsed_ns']
  groups.setdefault((n,p,k),[]).append(r)
  minor+=r['minor_faults'];major+=r['major_faults'];switches+=r['involuntary_switches'];pagechecks+=r['page_checks']
 asm=(ROOT/'measurements/kernels.s').read_text()
 branch=asm.split('sum_branch:',1)[1].split('.size\tsum_branch',1)[0]
 mask=asm.split('sum_mask:',1)[1].split('.size\tsum_mask',1)[0]
 assert re.search(r'\btbz\b',branch) and re.search(r'\bumaddl\b',mask) and not re.search(r'\btb[n]?z\b',mask)
 configs=[]
 for n in m['sizes']:
  for p in m['patterns']:
   for k in m['kernels']:
    rs=groups[n,p,k];c={'n':n,'pattern':p,'kernel':k,'count':len(rs)}
    for col in ['wall_ns_per_element','cpu_ns_per_element','cpu_fraction']:
     vals=[r[col] for r in rs];c[col]={'p50':statistics.median(vals),'min':min(vals),'max':max(vals)}
    b={r['round']:r for r in groups[n,p,'branch']}
    ratios=[b[r['round']]['wall_ns_per_element']/r['wall_ns_per_element'] for r in rs]
    c['paired_branch_speedup']={'median':statistics.median(ratios),'min':min(ratios),'max':max(ratios)}
    configs.append(c)
 result={'rows':len(rows),'page_checks':pagechecks,'minor_faults':minor,'major_faults':major,'involuntary_switches':switches,'correct':True,'branch_instruction':'tbz','mask_instruction':'umaddl','configs':configs}
 lines=['| N | pattern | kernel | wall ns/element p50 | CPU ns/element p50 | wall min-max | CPU fraction p50 | paired branch speedup |','| ---: | --- | --- | ---: | ---: | --- | ---: | ---: |']
 for c in configs:
  wall=c['wall_ns_per_element'];lines.append(f"| {c['n']} | {c['pattern']} | {c['kernel']} | {wall['p50']:.3f} | {c['cpu_ns_per_element']['p50']:.3f} | {wall['min']:.3f}-{wall['max']:.3f} | {c['cpu_fraction']['p50']*100:.2f}% | {c['paired_branch_speedup']['median']:.3f} |")
 return result,'\n'.join(lines)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--label',default='formal');args=p.parse_args();result,table=compute(args.label)
 dest=ROOT/'measurements' if args.label=='formal' else ROOT/'measurements'/args.label
 s=dest/'summary.json';t=dest/'table.md'
 if args.check:assert json.loads(s.read_text())==result;assert t.read_text()==table
 else:s.write_text(json.dumps(result,indent=2)+'\n');t.write_text(table)
 print('PASS: exact sums, input proportions, CPU/node, assembly and source identity.')
if __name__=='__main__':main()
