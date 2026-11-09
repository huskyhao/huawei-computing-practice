"""Two-copy dependency chain: intra-stream, host barrier, cross-stream event."""
import argparse,csv,hashlib,json,platform,random,time
from pathlib import Path
import acl
ROOT=Path(__file__).resolve().parents[1]
SIZES=(65536,4194304)
POLICIES=('one_stream','host_barrier','event_wait')
def ck(ret,op):
 if ret:raise RuntimeError(f'{op}: ACL error {ret}')
def main():
 p=argparse.ArgumentParser();p.add_argument('--label',default='formal');p.add_argument('--rounds',type=int,default=9);p.add_argument('--windows',type=int,default=40);args=p.parse_args()
 out=ROOT/'measurements'/args.label;out.mkdir(parents=True,exist_ok=False)
 meta={'rounds':args.rounds,'windows_per_config':args.windows,'sizes':list(SIZES),'policies':list(POLICIES),'seed':1108,'warmup_windows':8,'copies_per_window':2,'orders':[],'verified_windows':0,'python':platform.python_version(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
 ck(acl.init(),'init');ck(acl.rt.set_device(0),'set device')
 ctx,ret=acl.rt.create_context(0);ck(ret,'context')
 mode,ret=acl.rt.get_run_mode();ck(ret,'mode');assert mode==0
 meta.update(run_mode=mode,soc=acl.get_soc_name())
 streams=[];buffers=[];event=None;serial=0
 try:
  for _ in range(2):
   s,ret=acl.rt.create_stream();ck(ret,'stream');streams.append(s)
  for _ in range(3):
   b,ret=acl.rt.malloc(max(SIZES),2);ck(ret,'malloc');assert b%64==0;buffers.append(b)
  event,ret=acl.rt.create_event();ck(ret,'event')
  src,mid,dst=buffers;s0,s1=streams
  def copy(d,s,n,stream):ck(acl.rt.memcpy_async(d,max(SIZES),s,n,3,stream),'copy async')
  def window(n,policy):
   nonlocal serial
   serial+=1
   header=serial.to_bytes(8,'little')+bytes(range(248))
   payload=header*(n//256)
   ck(acl.rt.memcpy(src,max(SIZES),acl.util.bytes_to_ptr(payload),n,3),'source')
   ck(acl.rt.memset(mid,max(SIZES),165,n),'poison mid');ck(acl.rt.memset(dst,max(SIZES),90,n),'poison dst')
   t0=time.perf_counter_ns()
   copy(mid,src,n,s0)
   if policy=='one_stream':copy(dst,mid,n,s0);last=s0
   elif policy=='host_barrier':
    ck(acl.rt.synchronize_stream(s0),'producer host wait');copy(dst,mid,n,s1);last=s1
   else:
    ck(acl.rt.record_event(event,s0),'record event');ck(acl.rt.stream_wait_event(s1,event),'consumer event wait');copy(dst,mid,n,s1);last=s1
   t1=time.perf_counter_ns();ck(acl.rt.synchronize_stream(last),'consumer completion');t2=time.perf_counter_ns()
   if policy=='event_wait':
    ck(acl.rt.reset_event(event,s1),'reset event');ck(acl.rt.synchronize_stream(s1),'reset completion')
   t3=time.perf_counter_ns()
   assert acl.util.ptr_to_bytes(mid,n)==payload and acl.util.ptr_to_bytes(dst,n)==payload
   return [(t1-t0)/1000,(t2-t1)/1000,(t2-t0)/1000,(t3-t2)/1000,(t3-t0)/1000]
  for n in SIZES:
   for policy in POLICIES:
    for _ in range(8):window(n,policy)
  rng=random.Random(1108)
  with (out/'windows.csv').open('w',newline='') as f:
   w=csv.writer(f);w.writerow(['round','size_bytes','policy','window','submit_phase_us','final_wait_us','chain_us','recycle_us','reusable_us'])
   for r in range(args.rounds):
    order=[(n,m) for n in SIZES for m in POLICIES];rng.shuffle(order);meta['orders'].append(order)
    for n,m in order:
     for j in range(args.windows):w.writerow([r,n,m,j,*window(n,m)]);meta['verified_windows']+=1
     f.flush()
    print(f'round {r+1}/{args.rounds} complete',flush=True)
  meta.update(rows=meta['verified_windows'],copy_calls=meta['verified_windows']*2,all_mid_and_dst_bytes_verified=True,unique_header_windows=serial,allocation_alignment_64=True)
  (out/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
  print(json.dumps({'rows':meta['rows'],'correct':True}),flush=True)
 finally:
  for s in streams:ck(acl.rt.synchronize_stream(s),'final wait')
  if event is not None:ck(acl.rt.destroy_event(event),'destroy event')
  for b in reversed(buffers):ck(acl.rt.free(b),'free')
  for s in reversed(streams):ck(acl.rt.destroy_stream(s),'destroy stream')
  ck(acl.rt.destroy_context(ctx),'destroy context');ck(acl.rt.reset_device(0),'reset');ck(acl.finalize(),'finalize')
if __name__=='__main__':main()
