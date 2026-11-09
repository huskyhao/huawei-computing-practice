import argparse,csv,hashlib,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def percentile(xs,q):
 s=sorted(xs);pos=(len(s)-1)*q;i=int(pos);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(pos-i)
def compute(label="formal"):
 m=json.loads((ROOT/'measurements'/label/'run.json').read_text());rows=list(csv.DictReader((ROOT/'measurements'/label/'windows.csv').open()))
 assert m['script_sha256']==hashlib.sha256((ROOT/'scripts/benchmark.py').read_bytes()).hexdigest()
 assert m['run_mode']==0 and m['soc']=='Ascend310B1' and m['all_mid_and_dst_bytes_verified'] and m['allocation_alignment_64']
 assert len(rows)==m['rows']==m['rounds']*len(m['sizes'])*len(m['policies'])*m['windows_per_config']==m['verified_windows']
 assert m['copy_calls']==len(rows)*2
 assert m['unique_header_windows']==len(rows)+m['warmup_windows']*6
 groups={};rounds={};seen=set()
 for r in rows:
  n=int(r['size_bytes']);p=r['policy'];rd=int(r['round']);j=int(r['window'])
  assert n in m['sizes'] and p in m['policies'] and 0<=rd<m['rounds'] and 0<=j<m['windows_per_config']
  ident=(n,p,rd,j);assert ident not in seen;seen.add(ident)
  for col in ['submit_phase_us','final_wait_us','chain_us','recycle_us','reusable_us']:r[col]=float(r[col]);assert r[col]>0
  assert abs(r['submit_phase_us']+r['final_wait_us']-r['chain_us'])<1e-6
  assert abs(r['chain_us']+r['recycle_us']-r['reusable_us'])<1e-6
  groups.setdefault((n,p),[]).append(r);rounds.setdefault((n,p,rd),[]).append(r)
 configs=[]
 for n in m['sizes']:
  for p in m['policies']:
   rs=groups[n,p];c={'size_bytes':n,'policy':p,'count':len(rs)}
   for col in ['submit_phase_us','final_wait_us','chain_us','recycle_us','reusable_us']:
    values=[r[col] for r in rs];c[col]={'p50':statistics.median(values),'p95':percentile(values,.95),'min':min(values),'max':max(values)}
   for col in ['chain_us','reusable_us']:
    ratios=[statistics.mean(r[col] for r in rounds[n,'host_barrier',i])/statistics.mean(r[col] for r in rounds[n,p,i]) for i in range(m['rounds'])]
    c[col+'_paired_host_speedup']={'median':statistics.median(ratios),'min':min(ratios),'max':max(ratios)}
   configs.append(c)
 result={'rows':len(rows),'copy_calls':m['copy_calls'],'correct':True,'configs':configs}
 lines=['| bytes | policy | chain p50 us | chain p95 us | recycle p50 us | reusable p50 us | paired host speedup (chain / reusable) |','| ---: | --- | ---: | ---: | ---: | ---: | ---: |']
 for c in configs:
  lines.append(f"| {c['size_bytes']} | {c['policy']} | {c['chain_us']['p50']:.3f} | {c['chain_us']['p95']:.3f} | {c['recycle_us']['p50']:.3f} | {c['reusable_us']['p50']:.3f} | {c['chain_us_paired_host_speedup']['median']:.3f} / {c['reusable_us_paired_host_speedup']['median']:.3f} |")
 return result,'\n'.join(lines)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--label',default='formal');args=p.parse_args();result,table=compute(args.label)
 dest=ROOT/'measurements' if args.label=='formal' else ROOT/'measurements'/args.label
 s=dest/'summary.json';t=dest/'table.md'
 if args.check:assert json.loads(s.read_text())==result;assert t.read_text()==table
 else:s.write_text(json.dumps(result,indent=2)+'\n');t.write_text(table)
 print('PASS: dependency windows, completion accounting and source hash.')
if __name__=='__main__':main()
