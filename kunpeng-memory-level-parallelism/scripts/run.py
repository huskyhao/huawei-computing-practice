import argparse,csv,hashlib,json,os,random,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--rounds',type=int,default=9);p.add_argument('--target',type=float,default=0.15);args=p.parse_args()
 path=ROOT/'measurements/raw.csv'
 if path.exists():raise SystemExit('Refusing to overwrite raw.csv')
 rng=random.Random(731)
 meta={'rounds':args.rounds,'target_seconds':args.target,'seed':731,'cpu':4,'memory_node':0,'sizes_mib':[8,128],'chains':[1,2,4,8,16],
       'source_sha256':hashlib.sha256((ROOT/'src/bench.c').read_bytes()).hexdigest(),'orders':[]}
 started=time.time()
 with path.open('w',newline='') as f,(ROOT/'measurements/stdout.jsonl').open('w') as raw,(ROOT/'logs/jobs.stderr.txt').open('w') as err:
  writer=None
  for r in range(args.rounds):
   order=[(m,k) for m in [8,128] for k in [1,2,4,8,16]];rng.shuffle(order);meta['orders'].append(order)
   for mib,k in order:
    cmd=[os.environ.get('NUMACTL','numactl'),'--physcpubind=4','--membind=0',str(ROOT/'build/bench'),str(mib),str(k),str(args.target)]
    result=subprocess.run(cmd,text=True,capture_output=True,check=True,timeout=30)
    if result.stderr:err.write(result.stderr);err.flush()
    row={'round':r,**json.loads(result.stdout)}
    assert row['checksum_ok'] and row['major_faults']==0
    if writer is None:writer=csv.DictWriter(f,fieldnames=list(row));writer.writeheader()
    writer.writerow(row);f.flush();raw.write(json.dumps(row)+'\n');raw.flush()
   print(f'round {r+1}/{args.rounds} complete',flush=True)
 meta.update(rows=args.rounds*10,wall_seconds=time.time()-started)
 (ROOT/'measurements/run.json').write_text(json.dumps(meta,indent=2)+'\n')
if __name__=='__main__':main()
