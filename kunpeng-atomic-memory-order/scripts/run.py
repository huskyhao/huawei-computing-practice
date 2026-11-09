import argparse,csv,hashlib,json,os,random,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--rounds',type=int,default=9);p.add_argument('--target',type=float,default=.12);args=p.parse_args()
 path=ROOT/'measurements/raw.csv'
 if path.exists():raise SystemExit('Refusing to replace raw.csv')
 meta={'rounds':args.rounds,'target_seconds':args.target,'seed':1107,'worker_counts':[1,2,4],
       'policies':['relaxed','acq_rel','seq_cst'],'worker_cpus':[4,5,6,7],'controller_cpu':12,'memory_node':0,
       'source_sha256':hashlib.sha256((ROOT/'src/bench.c').read_bytes()).hexdigest(),'orders':[]}
 rng=random.Random(1107);start=time.monotonic()
 with path.open('w',newline='') as f,(ROOT/'measurements/stdout.jsonl').open('w') as raw:
  writer=None
  for r in range(args.rounds):
   order=[(n,m) for n in meta['worker_counts'] for m in meta['policies']];rng.shuffle(order);meta['orders'].append(order)
   for n,mode in order:
    command=[os.environ.get('NUMACTL','numactl'),'--physcpubind=4-7,12','--membind=0',str(ROOT/'build/bench'),str(n),mode,str(args.target)]
    result=subprocess.run(command,capture_output=True,text=True,check=True,timeout=45)
    row={'round':r,**json.loads(result.stdout)}
    assert row['correct'] and row['counter']==row['operations'] and row['major_faults']==0
    if writer is None:writer=csv.DictWriter(f,fieldnames=list(row));writer.writeheader()
    writer.writerow(row);f.flush();raw.write(json.dumps(row)+'\n');raw.flush()
   print(f'round {r+1}/{args.rounds} complete',flush=True)
 meta.update(rows=args.rounds*9,wall_seconds=time.monotonic()-start)
 (ROOT/'measurements/run.json').write_text(json.dumps(meta,indent=2)+'\n')
if __name__=='__main__':main()
