import argparse,csv,hashlib,json,os,random,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
POLICIES=['read_contiguous','write_contiguous','tile16','tile32','tile64']
def main():
 p=argparse.ArgumentParser();p.add_argument('--rounds',type=int,default=9);p.add_argument('--target',type=float,default=.12);args=p.parse_args()
 path=ROOT/'measurements/raw.csv'
 if path.exists():raise SystemExit('Refusing to overwrite raw.csv')
 meta={'rounds':args.rounds,'target_seconds':args.target,'seed':977,'cpu':4,'node':0,'sizes':[512,2048,4096],'policies':POLICIES,
       'source_sha256':hashlib.sha256((ROOT/'src/bench.c').read_bytes()).hexdigest(),'orders':[],'background_load':'shared; preflight showed other workloads; both wall and thread CPU time retained'}
 rng=random.Random(977);start=time.time()
 with path.open('w',newline='') as f,(ROOT/'measurements/stdout.jsonl').open('w') as raw:
  writer=None
  for r in range(args.rounds):
   order=[(n,policy) for n in meta['sizes'] for policy in POLICIES];rng.shuffle(order);meta['orders'].append(order)
   for n,policy in order:
    cmd=[os.environ.get('NUMACTL','numactl'),'--physcpubind=4','--membind=0',str(ROOT/'build/bench'),str(n),policy,str(args.target)]
    res=subprocess.run(cmd,capture_output=True,text=True,check=True,timeout=60)
    row={'round':r,**json.loads(res.stdout)}
    assert row['correct'] and row['major_faults']==0
    if writer is None:writer=csv.DictWriter(f,fieldnames=list(row));writer.writeheader()
    writer.writerow(row);f.flush();raw.write(json.dumps(row)+'\n');raw.flush()
   print(f'round {r+1}/{args.rounds} complete',flush=True)
 meta.update(rows=args.rounds*15,wall_seconds=time.time()-start)
 (ROOT/'measurements/run.json').write_text(json.dumps(meta,indent=2)+'\n')
if __name__=='__main__':main()
