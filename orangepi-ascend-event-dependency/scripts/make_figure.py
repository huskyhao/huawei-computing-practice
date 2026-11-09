import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
m=json.loads((ROOT/'measurements/summary.json').read_text())
fig,axs=plt.subplots(1,2,figsize=(11.5,4.3))
policies=['one_stream','host_barrier','event_wait']
for ax,n,label in zip(axs,[65536,4194304],['64 KiB per copy','4 MiB per copy']):
 for offset,col,color,name in [(-.18,'chain_us','#3b70a2','Chain complete'),(.18,'reusable_us','#df9535','Including event reset')]:
  cs=[next(c for c in m['configs'] if c['size_bytes']==n and c['policy']==p) for p in policies]
  xs=[i+offset for i in range(3)];ys=[c[col]['p50'] for c in cs]
  ax.bar(xs,ys,.34,color=color,label=name)
  ax.scatter(xs,[c[col]['p95'] for c in cs],s=24,color=color,edgecolor='black',zorder=4)
  for x,y in zip(xs,ys):ax.text(x,y+max(ys)*.025,f'{y:.1f}',ha='center',fontsize=8)
 ax.set_xticks(range(3),['One stream','Host barrier','Event wait']);ax.set_title(label)
 ax.set_ylabel('Microseconds / two-copy chain');ax.set_ylim(0,max(c['reusable_us']['p95'] for c in m['configs'] if c['size_bytes']==n)*1.18)
 ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
axs[0].legend(frameon=False,fontsize=8)
fig.suptitle('Dependent copies: completion and conservative event recycling')
fig.text(.5,.015,'Bars: p50; dots: p95; 360 windows per configuration. Source preparation and byte checks excluded.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.045,1,.94));fig.savefig(ROOT/'assets/event-dependency.png',dpi=180);plt.close(fig)
