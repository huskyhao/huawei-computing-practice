import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
m=json.loads((ROOT/'measurements/summary.json').read_text())
rows=list(csv.DictReader((ROOT/'measurements/formal/raw.csv').open()))
fig,axs=plt.subplots(1,2,figsize=(11.5,4.3),sharey=True)
patterns=['half','alternating','blocks32','shuffle']
for ax,n,label in zip(axs,[4096,524288],['4096 elements / 16 KiB','524288 elements / 2 MiB']):
 for offset,k,color,name in [(-.18,'branch','#3b70a2','Conditional branch (tbz)'),(.18,'mask','#df9535','Mask source (umaddl)')]:
  cs=[next(c for c in m['configs'] if c['n']==n and c['pattern']==p and c['kernel']==k) for p in patterns]
  xs=[i+offset for i in range(4)];ys=[c['wall_ns_per_element']['p50'] for c in cs]
  ax.bar(xs,ys,.34,color=color,label=name)
  for x,p in zip(xs,patterns):
   vals=[int(r['elapsed_ns'])/int(r['elements']) for r in rows if int(r['n'])==n and r['pattern']==p and r['kernel']==k]
   ax.scatter([x]*len(vals),vals,s=13,facecolor='white',edgecolor=color,zorder=4)
  for x,y in zip(xs,ys):ax.text(x,y+.1,f'{y:.3f}',ha='center',fontsize=8)
 ax.set_xticks(range(4),['Two halves','Alternating','Runs of 32','Shuffled']);ax.set_title(label)
 ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
axs[0].set_ylabel('Wall nanoseconds / element');axs[0].legend(frameon=False,fontsize=8)
axs[0].set_ylim(0,5.35)
fig.suptitle('Same multiset, same 50% selection, different order')
fig.text(.5,.015,'Bars: median; dots: all 9 batches. One CPU; scalar builds; no PMU attribution.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.045,1,.94));fig.savefig(ROOT/'assets/branch-patterns.png',dpi=180);plt.close(fig)
