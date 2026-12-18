"""Render stage means and per-round request medians from the original CSVs."""
import csv
from pathlib import Path
from statistics import mean, median

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets'
METHODS = {
    'python_bytes': 'Python 中转',
    'd2d': '直接拷贝',
    'shared': '共享缓冲区',
    'merged': '合并模型',
}
FIELDS = ['input_ns', 'front_ns', 'handoff_ns', 'back_ns', 'full_ns', 'read_ns']
ROUNDS, REPEATS = 11, 300
INK, FADED, GRID = '#132f42', '#496376', '#d9e4e9'
ORANGE, TEAL, BLUE, VIOLET = '#c9521f', '#006c74', '#23558b', '#65529f'


def load(label):
    grouped = {k: [[] for _ in range(ROUNDS)] for k in METHODS}
    stage_rows = {k: [] for k in METHODS}
    with (ROOT / 'measurements' / label / 'requests.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            k, rd, total = r['method'], int(r['round']), int(r['total_ns'])
            assert 0 <= rd < ROUNDS and total > 0
            grouped[k][rd].append(total)
            if label == 'formal':
                raw = [int(r[c]) for c in FIELDS]
                assert min(raw) >= 0 and sum(raw) == total
                # Combine the two I/O intervals. Full-model execution is not split.
                stage_rows[k].append((raw[0] + raw[-1], *raw[1:-1], total))
            else:
                assert all(r[c] == '' for c in FIELDS)
    assert all(len(a) == REPEATS for rounds in grouped.values() for a in rounds)
    medians = {k: [median(a)/1000 for a in rounds] for k, rounds in grouped.items()}
    means = {k: [mean(a)/1000 for a in zip(*rows)] for k, rows in stage_rows.items()}
    return means, medians


def style():
    installed = {x.name for x in font_manager.fontManager.ttflist}
    font = next((name for name in ('Microsoft YaHei', 'Noto Sans CJK SC', 'Source Han Sans SC',
                                    'PingFang SC', 'WenQuanYi Micro Hei', 'SimHei')
                 if name in installed), None)
    if font is None:
        raise SystemExit('A Chinese font such as Noto Sans CJK SC is required.')
    plt.rcParams.update({'font.family': font, 'font.size': 11, 'text.color': INK,
                         'xtick.color': FADED, 'ytick.color': INK, 'axes.labelcolor': FADED,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.spines.bottom': False, 'axes.spines.left': False,
                         'axes.axisbelow': True, 'grid.color': GRID, 'grid.linewidth': .7})


def stage_figure(means):
    fig = plt.figure(figsize=(11.2, 5.6))
    fig.text(.04, .902, '昇腾 310B1 四种推理方案的平均耗时', fontsize=19, weight='bold')
    fig.text(.04, .826, f'每种方案统计 {ROUNDS*REPEATS:,} 次请求，每次处理 64 条样本。单位为微秒。',
             color=FADED, fontsize=11)
    ax = fig.add_axes([.166, .265, .574, .47])
    ax.tick_params(length=0, pad=9)
    ax.grid(axis='x')
    ax.set_xlim(0, 400)
    ax.set_xticks(range(0, 401, 100))
    ax.set_ylim(3.5, -.5)
    ax.set_yticks(range(4), METHODS.values(), fontsize=12)
    colors = ['#b5c8d1', BLUE, ORANGE, TEAL, VIOLET]
    labels = ['输入与读回', '前段模型', '中间传递', '后段模型', '合并模型']
    for x, title, color in [(1.19, '中间传递', ORANGE), (1.395, '总耗时', INK)]:
        ax.text(x, 1.032, title, color=color, transform=ax.transAxes, ha='right', weight='bold')
    for y, k in enumerate(METHODS):
        *stages, total = means[k]
        left = 0
        for part, color in zip(stages, colors):
            ax.barh(y, part, height=.58, left=left, color=color)
            if part >= 55:
                ax.text(left + part/2, y, f'{part:.1f}', color='white', ha='center',
                        va='center', fontsize=11, weight='bold')
            left += part
        ax.text(1.19, y, f'{stages[2]:.2f}' if k != 'merged' else '—', color=ORANGE,
                ha='right', va='center', weight='bold', fontsize=12, transform=ax.get_yaxis_transform())
        ax.text(1.395, y, f'{total:.2f}', ha='right', va='center', weight='bold', fontsize=12,
                transform=ax.get_yaxis_transform())
    fig.legend(handles=[Patch(color=c, label=t) for c, t in zip(colors, labels)],
               loc='center', bbox_to_anchor=(.5,.124), ncol=5, frameon=False,
               handlelength=1.1, handletextpad=.6, columnspacing=1.9)
    fig.text(.04, .034, '共享缓冲区的传递计时包含条件判断和计时开销。合并模型没有单独的中间传递步骤。',
             color=FADED, fontsize=10.5)
    fig.savefig(OUT / 'stages.png', dpi=180)
    plt.close(fig)


def round_figure(formal, control):
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.9), sharey=True)
    fig.subplots_adjust(left=.078, right=.965, top=.675, bottom=.14, wspace=.1)
    fig.text(.04, .91, '昇腾 310B1 各轮完整请求时延中位数', weight='bold', fontsize=19)
    fig.text(.04, .837, f'每个点对应一种方案在该轮 {REPEATS} 次请求的中位数。两组实验独立运行，单位为微秒。',
             fontsize=11, color=FADED)
    lines = []
    rounds = list(range(1,ROUNDS+1))
    for panel, (ax, series, title) in enumerate(zip(axes, [formal, control],
                                                  ['分阶段计时', '仅在请求开始和结束时计时'])):
        ax.set_title(title, size=12.5, color=INK, pad=10, weight='bold')
        ax.tick_params(length=0, pad=6)
        ax.set_xlim(.65, ROUNDS+.35)
        ax.set_ylim(80, 420)
        ax.set_yticks(range(100,401,50))
        ax.set_xticks(rounds)
        ax.set_xlabel('轮次', labelpad=6)
        ax.grid(axis='y')
        for k, color, marker in zip(METHODS, [ORANGE, BLUE, TEAL, VIOLET], ['o','s','D','^']):
            line, = ax.plot(rounds, series[k], lw=2, marker=marker, ms=5, color=color, label=METHODS[k])
            if panel == 0:
                lines.append(line)
    fig.legend(handles=lines, loc='center', bbox_to_anchor=(.5,.765), ncol=4,
               frameon=False, handlelength=1.6, handletextpad=.6, columnspacing=2.5)
    fig.savefig(OUT / 'rounds.png', dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    means, formal = load('formal')
    _, control = load('control')
    OUT.mkdir(exist_ok=True)
    style()
    stage_figure(means)
    round_figure(formal, control)
