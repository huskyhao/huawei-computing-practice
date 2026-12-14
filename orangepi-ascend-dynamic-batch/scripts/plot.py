"""Illustrate the stored timing distributions. Requires Matplotlib and a Chinese font."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / 'measurements/formal/summary.json').read_text())
cases = data['cases']
out = ROOT / 'assets'
out.mkdir(exist_ok=True)
fonts = {f.name for f in fm.fontManager.ttflist}
font = next((f for f in ('Microsoft YaHei', 'Noto Sans CJK SC', 'Source Han Sans SC', 'SimHei',
                          'PingFang SC', 'WenQuanYi Micro Hei') if f in fonts), None)
if not font:
    raise SystemExit('Install a Chinese font such as Noto Sans CJK SC to plot.')
ink, gray, grid = '#132F42', '#456171', '#DAE4EA'
blue, orange = '#006B80', '#CF5924'
plt.rcParams.update({'font.family': font, 'text.color': ink, 'axes.labelcolor': gray,
                     'xtick.color': gray, 'ytick.color': ink, 'font.size': 12,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.spines.left': False, 'axes.spines.bottom': False})


def value(k, stage='total', kind='p50'):
    return cases[k]['stats_us'][stage][kind]


def canvas(title, note, height=5.8):
    fig = plt.figure(figsize=(10.4, height))
    ax = fig.add_axes([.222, .145, .74, .65])
    fig.text(.045, .915, title, fontsize=19, weight='bold')
    fig.text(.045, .845, note, color=gray, fontsize=11)
    ax.tick_params(length=0, pad=8)
    ax.grid(axis='x', color=grid, lw=.7)
    ax.set_axisbelow(True)
    return fig, ax


keys = [f'{policy}_{n}' for n in [17, 33, 64] for policy in ['dynamic', 'split']]
ys = [6, 5, 3.5, 2.5, 1, 0]
names = [('补至 ' if k.startswith('dynamic_') else '') +
         ' + '.join(map(str, cases[k]['plan'])) for k in keys]


def label_plans(ax):
    ax.set_yticks(ys, names)
    for y, key in zip(ys[::2], keys[::2]):
        ax.text(-.24, y-.5, key.split('_')[1]+' 行', transform=ax.get_yaxis_transform(),
                va='center', ha='left', weight='bold', fontsize=13)


fig, ax = canvas('昇腾 Ascend310B1 补零与拆批推理的请求时延',
                 '使用同一动态批量模型，条形表示时延中位数，圆点表示第 95 百分位数（微秒）。')
limit = max(value(k, kind='p95') for k in keys)
for i, (y, key) in enumerate(zip(ys, keys)):
    p50, p95 = value(key), value(key, kind='p95')
    color = orange if i % 2 else blue
    ax.barh(y, p50, height=.70, color=color)
    ax.plot([p50, p95], [y, y], linewidth=1.4, color=color)
    ax.scatter([p95], [y], s=30, color=color)
    ax.text(p50-limit*.028, y, f'{p50:.1f}', color='white', va='center', ha='right', weight='bold')
    ax.text(p95+limit*.02, y, f'{p95:.1f}', color=color, va='center', fontsize=11)
label_plans(ax)
ax.set_xlim(0, limit*1.16)
fig.text(.045, .035, f"每组测量 {data['repeats_per_case']:,} 次请求。拆批时依次执行两次推理，计时包含结果拼接。", fontsize=10, color=gray)
fig.savefig(out/'split.png', dpi=185)
plt.close(fig)

fig, ax = canvas('昇腾 Ascend310B1 补零与拆批推理各阶段的平均耗时',
                 '条形内标注同步执行耗时，右侧为每次请求的总耗时（微秒）。拆批时两次调用的耗时相加。', 6.2)
palette = ['#EDAC42', '#F68454', '#9074AF', '#13677E', '#59B6A5', '#AABDC9']
labels = ['切片与补零', '输入拷贝', '设置批量', '同步执行', '结果读回', '拼接等开销']
stages = ['pack', 'copy', 'set', 'execute', 'read', 'other']
limit = max(value(k, kind='mean') for k in keys)
for y, key in zip(ys, keys):
    left = 0
    for col, stage in zip(palette, stages):
        width = value(key, stage, 'mean')
        ax.barh(y, width, left=left, height=.69, color=col)
        if stage == 'execute':
            ax.text(left+width/2, y, f'{width:.1f}', ha='center', va='center', color='white', weight='bold')
        left += width
    ax.text(left+limit*.019, y, f'{left:.1f}', va='center', fontsize=11)
label_plans(ax)
ax.set_xlim(0, limit*1.13)
fig.legend(handles=[Patch(color=c, label=t) for c, t in zip(palette, labels)],
           loc='lower center', bbox_to_anchor=(.5,.008), frameon=False, ncol=6,
           handlelength=1.0, handletextpad=.55, columnspacing=1.3, fontsize=11)
fig.savefig(out/'stages.png', dpi=185)
plt.close(fig)
