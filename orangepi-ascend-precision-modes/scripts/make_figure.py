
from pathlib import Path
import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
s=json.loads((ROOT/'measurements/summary.json').read_text(encoding='utf-8'))
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,2,figsize=(12,4.6))
if 'modes' in s:
 names=[n for n,v in s['modes'].items() if v['status']=='compiled'];rows=[s['modes'][n] for n in names];x=list(range(len(names)))
 labels=[n.replace('_','\n') for n in names]
 axes[0].bar(x,[r['p50_us'] for r in rows],color=['#287e99','#4e9d77','#bc8145'][:len(rows)],label='p50')
 axes[0].plot(x,[r['p95_us'] for r in rows],'ko',label='p95');axes[0].set_ylabel('Microseconds / completed batch')
 axes[1].plot(x,[r['rmse'] for r in rows],'s',color='#287e99',markersize=7,label='RMSE')
 axes[1].plot(x,[r['max_abs_error'] for r in rows],'ko',label='Max absolute error');axes[1].set_ylabel('Logit error vs NumPy FP32')
 for ax in axes:ax.set_xticks(x,labels)
 axes[0].set_title('Same graph and I/O, separately compiled models');axes[1].set_title('360 samples, fixed weights and inputs')
 fig.suptitle('Ascend310B1: precision-mode policy, not a datatype guarantee')
 name='precision-modes.png'
else:
 for mode,color in [('relaxed','#287e99'),('acq_rel','#4e9d77'),('seq_cst','#bc8145')]:
  rows=[r for r in s['groups'] if r['mode']==mode];x=[r['threads'] for r in rows]
  axes[0].plot(x,[r['million_ops_per_second'] for r in rows],marker='o',label=mode,color=color)
  axes[1].errorbar(x,[r['p50_ns_per_op'] for r in rows],yerr=[[r['p50_ns_per_op']-r['min_ns_per_op'] for r in rows],[r['max_ns_per_op']-r['p50_ns_per_op'] for r in rows]],marker='o',label=mode,color=color,capsize=3)
 for ax in axes:ax.set_xticks([1,2,4]);ax.set_xlabel('Workers sharing one atomic counter')
 axes[0].set_ylabel('Million increments / second');axes[1].set_ylabel('Amortized nanoseconds / operation')
 axes[0].set_title('Aggregate throughput');axes[1].set_title('Median and full range across 9 rounds')
 fig.suptitle('TaiShan-v110 + LSE: correct counts, compile-time memory orders')
 name='atomic-memory-order.png'
for ax in axes:ax.grid(alpha=.2);ax.legend(frameon=False)
if 'modes' in s:
 axes[1].set_yscale('log')
 axes[0].legend(loc='lower right',framealpha=.9)
fig.tight_layout();fig.savefig(ROOT/'assets'/name,dpi=160);print(ROOT/'assets'/name)
