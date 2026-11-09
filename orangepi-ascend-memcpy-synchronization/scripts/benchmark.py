"""Copy completion windows, not inference. Same warm source/destination buffers.
Every window poisons destination and verifies all bytes after completion.
"""
import argparse,csv,hashlib,json,platform,random,time
from pathlib import Path
import acl
ROOT=Path(__file__).resolve().parents[1]
SIZES=(8192,131072,1048576,8388608)
POLICIES=('sync','async_wait_each','async_group16')
def ck(ret,op):
 if ret:raise RuntimeError(f'{op}: ACL error {ret}')
def main():
 p=argparse.ArgumentParser();p.add_argument('--label',default='formal');p.add_argument('--rounds',type=int,default=9);p.add_argument('--windows',type=int,default=12);args=p.parse_args()
 out=ROOT/'measurements'/args.label;out.mkdir(parents=True,exist_ok=False)
 meta={'rounds':args.rounds,'windows_per_config':args.windows,'copies_per_window':16,'seed':977,
       'python':platform.python_version(),'sizes':list(SIZES),'policies':list(POLICIES),'orders':[],
       'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'verified_windows':0,'warmup_windows':5}
 ck(acl.init(),'init');ck(acl.rt.set_device(0),'set_device')
 context,ret=acl.rt.create_context(0);ck(ret,'create_context')
 mode,ret=acl.rt.get_run_mode();ck(ret,'get_run_mode');assert mode==0
 meta.update(run_mode=mode,soc=acl.get_soc_name())
 stream=src=dst=None
 try:
  stream,ret=acl.rt.create_stream();ck(ret,'create_stream')
  src,ret=acl.rt.malloc(max(SIZES),2);ck(ret,'malloc src')
  dst,ret=acl.rt.malloc(max(SIZES),2);ck(ret,'malloc dst')
  assert src%64==0 and dst%64==0
  meta['allocation_alignment_64']=True
  def window(size,policy,payload):
   ck(acl.rt.memset(dst,max(SIZES),165,size),'poison destination')
   t0=time.perf_counter_ns()
   for _ in range(16):
    if policy=='sync':ck(acl.rt.memcpy(dst,max(SIZES),src,size,3),'memcpy')
    else:
     ck(acl.rt.memcpy_async(dst,max(SIZES),src,size,3,stream),'memcpy_async')
     if policy=='async_wait_each':ck(acl.rt.synchronize_stream(stream),'wait each')
   t1=time.perf_counter_ns()
   if policy=='async_group16':ck(acl.rt.synchronize_stream(stream),'wait group')
   t2=time.perf_counter_ns()
   actual=acl.util.ptr_to_bytes(dst,size)
   assert actual==payload,'Copy output differs from expected pattern'
   return [(t1-t0)/1000,(t2-t1)/1000,(t2-t0)/1000]
  payloads={s:bytes(range(256))*(s//256) for s in SIZES}
  for size in SIZES:
   payload=payloads[size]
   ck(acl.rt.memcpy(src,max(SIZES),acl.util.bytes_to_ptr(payload),size,3),'prepare source')
   for policy in POLICIES:
    for _ in range(5):window(size,policy,payload)
  rng=random.Random(977)
  with (out/'windows.csv').open('w',newline='') as f:
   writer=csv.writer(f);writer.writerow(['round','size_bytes','policy','window','copies','submit_phase_us','final_wait_us','complete_us'])
   for r in range(args.rounds):
    order=[(size,policy) for size in SIZES for policy in POLICIES];rng.shuffle(order);meta['orders'].append(order)
    for size,policy in order:
     payload=payloads[size]
     ck(acl.rt.memcpy(src,max(SIZES),acl.util.bytes_to_ptr(payload),size,3),'prepare source')
     for w in range(args.windows):
      times=window(size,policy,payload);writer.writerow([r,size,policy,w,16,*times]);meta['verified_windows']+=1
     f.flush()
    print(f'round {r+1}/{args.rounds} complete',flush=True)
  meta['rows']=args.rounds*args.windows*len(SIZES)*len(POLICIES)
  meta['copy_calls']=meta['rows']*16
  (out/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
  print(json.dumps({'rows':meta['rows'],'copy_calls':meta['copy_calls'],'all_bytes_verified':True}),flush=True)
 finally:
  if stream is not None:ck(acl.rt.synchronize_stream(stream),'final synchronize');ck(acl.rt.destroy_stream(stream),'destroy stream')
  if dst is not None:ck(acl.rt.free(dst),'free dst')
  if src is not None:ck(acl.rt.free(src),'free src')
  ck(acl.rt.destroy_context(context),'destroy context');ck(acl.rt.reset_device(0),'reset device');ck(acl.finalize(),'finalize')
if __name__=='__main__':main()
