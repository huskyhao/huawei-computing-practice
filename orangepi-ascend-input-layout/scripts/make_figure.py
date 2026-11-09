
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
s=json.loads((ROOT/'measurements/summary.json').read_text(encoding='utf-8'))
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white'})
if 'policies' in s:
 labels=['C + bytes','C + pointer','Strided + bytes','Strided + pointer'];keys=list(s['policies'])
 fig,axes=plt.subplots(1,2,figsize=(12,4.4))
 for metric,ax in [('total_us',axes[0]),('pack_us',axes[1])]:
  med=[s['policies'][k][metric]['p50'] for k in keys];p95=[s['policies'][k][metric]['p95'] for k in keys]
  ax.bar(range(4),med,color=['#247c99','#3ca98d','#d4a650','#a56bb5'],width=.62,label='p50')
  ax.plot(range(4),p95,'ko',label='p95',markersize=4)
  ax.set_xticks(range(4),labels,rotation=18,ha='right');ax.set_ylabel('Microseconds');ax.grid(axis='y',alpha=.18)
  ax.set_title('Completed request latency' if metric=='total_us' else 'Input packing + pointer preparation')
  ax.legend(frameon=False)
 fig.suptitle('Ascend310B1: fixed batch=32, 8 KiB input, four correct paths')
 path=ROOT/'assets/input-layout-latency.png'
else:
 fig,axes=plt.subplots(1,2,figsize=(12,4.4))
 for mib,color in [(8,'#247c99'),(128,'#bf773a')]:
  rows=[r for r in s['groups'] if r['mib']==mib];x=[r['chains'] for r in rows];y=[r['median_ns_per_load'] for r in rows]
  axes[0].errorbar(x,y,yerr=[[v-r['min_ns_per_load'] for v,r in zip(y,rows)],[r['max_ns_per_load']-v for v,r in zip(y,rows)]],marker='o',color=color,capsize=3,label=f'{mib} MiB')
  axes[1].plot(x,[1000/v for v in y],marker='o',color=color,label=f'{mib} MiB')
 for ax in axes:
  ax.set_xscale('log',base=2);ax.set_xticks([1,2,4,8,16],[1,2,4,8,16]);ax.set_xlabel('Independent pointer chains');ax.grid(alpha=.18);ax.legend(frameon=False)
 axes[0].set_ylabel('Nanoseconds per load');axes[0].set_title('Median and full range across 9 rounds')
 axes[1].set_ylabel('Million random loads / second');axes[1].set_title('Single-core throughput')
 fig.suptitle('TaiShan-v110: CPU 4, NUMA node 0, 128-byte nodes')
 path=ROOT/'assets/memory-level-parallelism.png'
fig.tight_layout();fig.savefig(path,dpi=160);print(path)
