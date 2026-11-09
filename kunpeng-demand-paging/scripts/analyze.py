import argparse,csv,hashlib,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PHASES=['map','prepare','read_zero','first_write','second_write']
def pct(xs,q):
 s=sorted(xs);x=(len(s)-1)*q;i=int(x);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(x-i)
def compute(label='formal'):
 m=json.loads((ROOT/'measurements'/label/'run.json').read_text())
 for name,digest in m['source_hashes'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
 rows=list(csv.DictReader((ROOT/'measurements'/label/'raw.csv').open()))
 assert len(rows)==m['rows']==m['rounds']*m['repeats']*6
 groups={};byround={};seen=set();switches=0;pages=0
 for raw in rows:
  r={k:(v if k in ['policy','correct'] else int(v)) for k,v in raw.items()};n=r['mib'];policy=r['policy'];rd=r['round'];j=r['sample']
  assert n in m['sizes_mib'] and policy in m['policies'] and 0<=rd<m['rounds'] and 0<=j<m['repeats']
  key=(n,policy,rd,j);assert key not in seen;seen.add(key)
  count=n*1024*1024//8
  assert r['correct']=='True' and r['sum']==count*(count-1)//2*17+count*11
  assert r['cpu']==4 and r['node']==0 and r['pages']==n*256 and r['page_checks']==1
  assert r['anon_huge_kib']==0 and r['kernel_page_kib']==4 and r['rss_write_kib']==n*1024
  expected=0 if policy=='lazy' else n*1024
  assert r['rss_prepare_kib']==r['rss_read_kib']==expected
  for phase in PHASES:
   assert r[phase+'_wall_ns']>0 and r[phase+'_cpu_ns']>0 and r[phase+'_major']==0 and r[phase+'_minor']>=0
   switches+=r[phase+'_switches']
  r['work_to_first_write_ns']=sum(r[p+'_wall_ns'] for p in PHASES[:4])
  groups.setdefault((n,policy),[]).append(r);byround.setdefault((n,policy,rd),[]).append(r);pages+=1
 configs=[]
 for n in m['sizes_mib']:
  for policy in m['policies']:
   rs=groups[n,policy];c={'mib':n,'policy':policy,'count':len(rs),'rss_prepare_kib':rs[0]['rss_prepare_kib'],'rss_read_kib':rs[0]['rss_read_kib'],'rss_write_kib':rs[0]['rss_write_kib']}
   for phase in PHASES+['work_to_first_write']:
    col=phase+'_wall_ns' if phase in PHASES else 'work_to_first_write_ns';vals=[r[col]/1e6 for r in rs]
    c[phase+'_ms']={'p50':statistics.median(vals),'p95':pct(vals,.95),'min':min(vals),'max':max(vals)}
    if phase in PHASES:
     vals=[r[phase+'_minor'] for r in rs];c[phase+'_minor']={'p50':statistics.median(vals),'min':min(vals),'max':max(vals)}
     vals=[r[phase+'_cpu_ns']/r[phase+'_wall_ns'] for r in rs];c[phase+'_cpu_fraction_p50']=statistics.median(vals)
   ratios=[statistics.mean(r['work_to_first_write_ns'] for r in byround[n,'lazy',rd])/statistics.mean(r['work_to_first_write_ns'] for r in byround[n,policy,rd]) for rd in range(m['rounds'])]
   c['paired_lazy_work_speedup']={'median':statistics.median(ratios),'min':min(ratios),'max':max(ratios)}
   configs.append(c)
 result={'rows':len(rows),'page_checks':pages,'major_faults':0,'switches':switches,'configs':configs}
 lines=['| MiB | policy | map ms | prepare ms | zero read ms | first write ms | second write ms | measured work to first write ms | paired lazy work speedup |','| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
 for c in configs:
  parts=[f"| {c['mib']} | {c['policy']}"]+[f"{c[p+'_ms']['p50']:.3f}" for p in PHASES+['work_to_first_write']]+[f"{c['paired_lazy_work_speedup']['median']:.3f} |"];lines.append(' | '.join(parts))
 lines+=['','| MiB | policy | prepare / zero-read / first-write / second-write minor faults p50 | RSS after prepare / read / write KiB |','| ---: | --- | --- | --- |']
 for c in configs:lines.append(f"| {c['mib']} | {c['policy']} | "+' / '.join(str(c[p+'_minor']['p50']) for p in PHASES[1:])+f" | {c['rss_prepare_kib']} / {c['rss_read_kib']} / {c['rss_write_kib']} |")
 return result,'\n'.join(lines)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--label',default='formal');p.add_argument('--check',action='store_true');a=p.parse_args();result,table=compute(a.label)
 dest=ROOT/'measurements' if a.label=='formal' else ROOT/'measurements'/a.label;s=dest/'summary.json';t=dest/'table.md'
 if a.check:assert json.loads(s.read_text())==result;assert t.read_text()==table
 else:s.write_text(json.dumps(result,indent=2)+'\n');t.write_text(table)
 print('PASS: complete contents, RSS/fault records, CPU/page constraints and phase statistics.')
if __name__=='__main__':main()
