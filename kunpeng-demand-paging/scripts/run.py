import argparse,csv,hashlib,json,os,platform,random,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--label',default='formal');p.add_argument('--rounds',type=int,default=9);p.add_argument('--repeats',type=int,default=3);args=p.parse_args()
 out=ROOT/'measurements'/args.label;out.mkdir(parents=True,exist_ok=False)
 meta={'rounds':args.rounds,'repeats':args.repeats,'sizes_mib':[8,128],'policies':['lazy','populate_write','page_touch'],'seed':1109,'cpu':4,'memory_node':0,'python':platform.python_version(),'orders':[],'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['src/bench.c','src/kernels.c','scripts/run.py','scripts/run.sh']}}
 rng=random.Random(1109)
 with (out/'raw.csv').open('w',newline='') as f:
  writer=None
  for rd in range(args.rounds):
   order=[(n,p) for n in meta['sizes_mib'] for p in meta['policies']];rng.shuffle(order);meta['orders'].append(order)
   for n,policy in order:
    for j in range(args.repeats):
     cmd=[os.environ.get('NUMACTL','numactl'),'--physcpubind=4','--membind=0',str(ROOT/'build/bench'),str(n),policy]
     r=subprocess.run(cmd,capture_output=True,text=True,check=True,timeout=30)
     row={'round':rd,'sample':j,**json.loads(r.stdout)};assert row['correct']
     if writer is None:writer=csv.DictWriter(f,fieldnames=list(row));writer.writeheader()
     writer.writerow(row);f.flush()
   print(f'round {rd+1}/{args.rounds} complete',flush=True)
 meta['rows']=args.rounds*6*args.repeats;(out/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
if __name__=='__main__':main()
