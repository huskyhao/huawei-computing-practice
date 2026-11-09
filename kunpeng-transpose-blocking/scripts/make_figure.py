
from pathlib import Path
import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
s=json.loads((ROOT/'measurements/summary.json').read_text(encoding='utf-8'))
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,2,figsize=(12,4.5))
if 'copy_calls' in s:
 policies=['sync','async_wait_each','async_group16'];sizes=[8192,131072,1048576,8388608];labels=['8 KiB','128 KiB','1 MiB','8 MiB']
 for policy in policies:
  rows=[r for r in s['groups'] if r['policy']==policy]
  axes[0].plot(range(4),[r['complete_us_per_copy_p50'] for r in rows],marker='o',label=policy)
 rows=[r for r in s['groups'] if r['policy']=='async_group16']
 axes[1].plot(range(4),[r['submit_us_per_copy_p50']*16 for r in rows],marker='o',label='Submission phase (16 copies)')
 axes[1].plot(range(4),[r['complete_us_per_copy_p50']*16 for r in rows],marker='o',label='Completion incl. final wait')
 for ax in axes:ax.set_xticks(range(4),labels);ax.set_yscale('log');ax.set_xlabel('Copy size')
 axes[0].set_ylabel('Median completed microseconds / copy');axes[1].set_ylabel('Median microseconds / 16-copy window')
 axes[0].set_title('Completed copy cost, not enqueue-only cost');axes[1].set_title('Async group: submission and completion')
 fig.suptitle('Ascend310B1: warm D2D buffers, every window byte-verified')
 name='copy-completion.png'
else:
 policies=['read_contiguous','write_contiguous','tile16','tile32','tile64'];sizes=[512,2048,4096]
 for policy in policies:
  rows=[r for r in s['groups'] if r['policy']==policy]
  for ax,metric in [(axes[0],'wall_ns_per_element_p50'),(axes[1],'cpu_ns_per_element_p50')]:
   ax.plot(range(3),[r[metric] for r in rows],marker='o',label=policy)
 for ax in axes:
  ax.set_xticks(range(3),sizes);ax.set_xlabel('Square matrix dimension');ax.set_yscale('log');ax.set_ylabel('Median nanoseconds / element')
 axes[0].set_title('Wall clock: includes descheduling');axes[1].set_title('Thread CPU time: execution + stalls')
 fig.suptitle('TaiShan-v110: scalar transpose under shared background load')
 name='transpose-blocking.png'
for ax in axes:ax.grid(alpha=.2);ax.legend(frameon=False,fontsize=8)
fig.tight_layout();fig.savefig(ROOT/'assets'/name,dpi=160)
print(ROOT/'assets'/name)
