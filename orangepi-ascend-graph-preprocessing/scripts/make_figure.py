import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
m=json.loads((ROOT/'measurements/summary.json').read_text());cs=m['configs'];methods=[c['method'] for c in cs]
fig,axs=plt.subplots(1,2,figsize=(11.5,4.3))
colors=['#3b70a2','#df9535','#529b7c']
ys=[c['complete_us']['p50'] for c in cs]
axs[0].bar(range(3),ys,color=colors,width=.6)
axs[0].scatter(range(3),[c['complete_us']['p95'] for c in cs],color='black',s=25,label='p95')
for i,y in enumerate(ys):axs[0].text(i,y-8,f'{y:.2f}',ha='center',color='white',fontweight='bold')
axs[0].set_ylim(0,145);axs[0].set_ylabel('Completed request / microseconds');axs[0].legend(frameon=False)
axs[0].set_title('Batch 32: bars p50, dots p95')
rows=list(csv.DictReader((ROOT/'measurements/formal/requests.csv').open()))
stages=['prepare_us','input_copy_us','execute_us','output_us'];bottom=[0,0,0]
for col,color,label in zip(stages,['#7ba9c9','#aec9d6','#dca54d','#78b39b'],['Prepare','Input copy','Execute','Output']):
 vals=[sum(float(r[col]) for r in rows if r['method']==method)/sum(r['method']==method for r in rows) for method in methods]
 axs[1].bar(range(3),vals,bottom=bottom,color=color,label=label,width=.6);bottom=[b+v for b,v in zip(bottom,vals)]
axs[1].set_ylabel('Mean request stages / microseconds');axs[1].set_title('Stage means add to mean completion');axs[1].legend(frameon=False,fontsize=8)
for ax in axs:
 ax.set_xticks(range(3),['CPU normalize','Graph uint8','Prepacked FP32'])
 ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
fig.suptitle('Move preprocessing across the model input boundary')
fig.text(.5,.015,'Same weights and outputs. 8100 requests per path. Prepacked FP32 excludes raw preprocessing.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.045,1,.94));fig.savefig(ROOT/'assets/graph-preprocessing.png',dpi=180);plt.close(fig)
