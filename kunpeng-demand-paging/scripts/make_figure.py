import csv,json,statistics
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
m=json.loads((ROOT/'measurements/summary.json').read_text());rows=list(csv.DictReader((ROOT/'measurements/formal/raw.csv').open()))
policies=['lazy','populate_write','page_touch'];phases=['map','prepare','read_zero','first_write'];labels=['Mapping','Writable prefault','Read zeros','First full write'];colors=['#b6c6d0','#df9535','#529b7c','#3b70a2']
fig,axs=plt.subplots(1,2,figsize=(11.5,4.3))
for ax,n in zip(axs,[8,128]):
 bottom=[0,0,0]
 for phase,label,color in zip(phases,labels,colors):
  values=[statistics.mean(int(r[phase+'_wall_ns'])/1e6 for r in rows if int(r['mib'])==n and r['policy']==p) for p in policies]
  ax.bar(range(3),values,bottom=bottom,color=color,label=label,width=.6);bottom=[a+b for a,b in zip(bottom,values)]
 for i,v in enumerate(bottom):ax.text(i,v*1.025,f'{v:.2f}',ha='center')
 ax.set_xticks(range(3),['Lazy','Populate write','Page touch']);ax.set_title(f'{n} MiB fresh anonymous mapping')
 ax.set_ylabel('Sum of measured stage means / ms');ax.set_ylim(0,max(bottom)*1.2);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
axs[0].legend(frameon=False,fontsize=8)
fig.suptitle('Writable prefaulting moves work before the first access')
fig.text(.5,.015,'27 mappings per configuration. Stage gaps, smaps scans, verification and unmap are excluded.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.045,1,.94));fig.savefig(ROOT/'assets/demand-paging.png',dpi=180);plt.close(fig)
