import argparse,csv,hashlib,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def pct(xs,q):
 s=sorted(xs);x=(len(s)-1)*q;i=int(x);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(x-i)
def compute(label='formal'):
 prep=json.loads((ROOT/'measurements/prepare.json').read_text());comp=json.loads((ROOT/'measurements/compile.json').read_text());m=json.loads((ROOT/'measurements'/label/'run.json').read_text())
 assert prep['normalization_roundtrip_exact'] and prep['onnx_reference_bitwise_equal'] and prep['onnx_reference_max_delta']==0
 assert comp['soc']=='Ascend310B1' and comp['precision_mode']==m['precision_mode']=='must_keep_origin_dtype'
 for name,v in comp['models'].items():
  assert v['status']=='compiled' and v['returncode']==0 and v['source_onnx_sha256']==prep['source_hashes'][name+'.onnx']
  p=ROOT/'models'/f'{name}.om'
  if p.exists():assert hashlib.sha256(p.read_bytes()).hexdigest()==v['om_sha256']
 assert m['script_sha256']==hashlib.sha256((ROOT/'scripts/benchmark.py').read_bytes()).hexdigest() and m['source_hashes']==prep['source_hashes']
 for name,digest in m['source_hashes'].items():
  p=ROOT/'models'/name
  if p.exists():assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
 assert m['run_mode']==0 and m['soc']=='Ascend310B1' and m['graph_vs_cpu_path_bitwise_equal'] and m['graph_vs_cpu_path_max_abs_delta']==0
 for method,v in m['validation'].items():
  assert v['samples']==360 and v['correct']==352 and v['cpu_prediction_agreement']==1
  model='graph_u8' if method=='graph_u8' else 'normalized_f32'
  assert v['input_bytes']==(2048 if method=='graph_u8' else 8192) and v['om_sha256']==comp['models'][model]['om_sha256']
 rows=list(csv.DictReader((ROOT/'measurements'/label/'requests.csv').open()))
 assert len(rows)==m['rows']==m['timed_outputs_verified']==m['rounds']*m['repeats']*3
 groups={};byround={};seen=set();cols=['prepare_us','input_copy_us','execute_us','output_us','complete_us']
 for r in rows:
  rd=int(r['round']);method=r['method'];j=int(r['sample']);idx=int(r['input_index'])
  assert 0<=rd<m['rounds'] and method in m['methods'] and 0<=j<m['repeats'] and idx==j%12
  key=(rd,method,j);assert key not in seen;seen.add(key)
  for col in cols:r[col]=float(r[col]);assert r[col]>0
  assert abs(sum(r[c] for c in cols[:-1])-r['complete_us'])<1e-6
  groups.setdefault(method,[]).append(r);byround.setdefault((rd,method),[]).append(r)
 configs=[]
 for method in m['methods']:
  rs=groups[method];c={'method':method,'count':len(rs),'validation':m['validation'][method]}
  for col in cols:
   vals=[r[col] for r in rs];c[col]={'p50':statistics.median(vals),'p95':pct(vals,.95),'min':min(vals),'max':max(vals)}
  ratios=[statistics.mean(r['complete_us'] for r in byround[rd,'cpu_normalize'])/statistics.mean(r['complete_us'] for r in byround[rd,method]) for rd in range(m['rounds'])]
  c['paired_cpu_speedup']={'median':statistics.median(ratios),'min':min(ratios),'max':max(ratios)}
  configs.append(c)
 result={'rows':len(rows),'graph_vs_cpu_path_bitwise_equal':True,'configs':configs}
 lines=['| path | input bytes | prepare p50 us | copy p50 us | execute p50 us | output p50 us | complete p50 / p95 us | paired CPU speedup |','| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |']
 for c in configs:
  lines.append(f"| {c['method']} | {c['validation']['input_bytes']} | {c['prepare_us']['p50']:.3f} | {c['input_copy_us']['p50']:.3f} | {c['execute_us']['p50']:.3f} | {c['output_us']['p50']:.3f} | {c['complete_us']['p50']:.3f} / {c['complete_us']['p95']:.3f} | {c['paired_cpu_speedup']['median']:.3f} |")
 return result,'\n'.join(lines)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--label',default='formal');p.add_argument('--check',action='store_true');a=p.parse_args();result,table=compute(a.label)
 dest=ROOT/'measurements' if a.label=='formal' else ROOT/'measurements'/a.label;s=dest/'summary.json';t=dest/'table.md'
 if a.check:assert json.loads(s.read_text())==result;assert t.read_text()==table
 else:s.write_text(json.dumps(result,indent=2)+'\n');t.write_text(table)
 print('PASS: graph/weights identity, exact outputs, rows and timing accounting.')
if __name__=='__main__':main()
