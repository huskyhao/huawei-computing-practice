import argparse,csv,hashlib,json,os,random,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--label',default='formal');p.add_argument('--rounds',type=int,default=9);p.add_argument('--target',type=float,default=.12);args=p.parse_args()
 out=ROOT/'measurements'/args.label;out.mkdir(parents=True,exist_ok=False)
 meta={'rounds':args.rounds,'target_seconds':args.target,'seed':1108,'sizes':[4096,524288],'patterns':['half','alternating','blocks32','shuffle'],'kernels':['branch','mask'],'cpu':4,'memory_node':0,'orders':[],'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['src/bench.c','src/kernels.c','scripts/run.sh','scripts/run.py']}}
 rng=random.Random(1108);start=time.monotonic()
 with (out/'raw.csv').open('w',newline='') as f:
  writer=None
  for r in range(args.rounds):
   order=[(n,p,k) for n in meta['sizes'] for p in meta['patterns'] for k in meta['kernels']];rng.shuffle(order);meta['orders'].append(order)
   for n,pattern,k in order:
    command=[os.environ.get('NUMACTL','numactl'),'--physcpubind=4','--membind=0',str(ROOT/'build/bench'),str(n),pattern,k,str(args.target)]
    result=subprocess.run(command,capture_output=True,text=True,check=True,timeout=45)
    row={'round':r,**json.loads(result.stdout)};assert row['correct'] and row['answer']==row['expected'] and not row['major_faults']
    if writer is None:writer=csv.DictWriter(f,fieldnames=list(row));writer.writeheader()
    writer.writerow(row);f.flush()
   print(f'round {r+1}/{args.rounds} complete',flush=True)
 meta.update(rows=args.rounds*16,wall_seconds=time.monotonic()-start)
 (out/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
if __name__=='__main__':main()
