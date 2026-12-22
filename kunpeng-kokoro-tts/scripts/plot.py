"""Draw figures directly from the validated per-request measurements."""
import argparse
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from analyze import describe, validate
from plan import THREADS, SR

INK, MUTED, GRID = "#122f43", "#435e72", "#dce6eb"
BLUE, RED = "#006d85", "#c34c1e"


def setup():
    candidates = [os.environ.get("CJK_FONT", ""), "C:/Windows/Fonts/msyh.ttc",
                  "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                  "/System/Library/Fonts/PingFang.ttc"]
    path = next((f for f in candidates if Path(f).is_file()), None)
    if path is None:
        raise ValueError("Point CJK_FONT at a Chinese font file")
    font_manager.fontManager.addfont(path)
    family = font_manager.FontProperties(fname=path).get_name()
    plt.rcParams.update({"font.family":family, "font.size":12, "text.color":INK,
                         "axes.labelcolor":INK, "axes.unicode_minus":False,
                         "xtick.color":MUTED, "ytick.color":MUTED, "axes.spines.top":False,
                         "axes.spines.right":False, "axes.edgecolor":GRID, "axes.axisbelow":True,
                         "figure.facecolor":"white", "savefig.dpi":165})


def rtf_chart(rows, groups, path):
    fig, ax = plt.subplots(figsize=(10.5, 6.1))
    fig.subplots_adjust(left=.105, right=.965, bottom=.235, top=.79)
    fig.text(.048, .917, "每生成一秒中文语音，要等多久？", fontsize=20, weight="bold")
    fig.text(.05, .855, "Kokoro INT8   /   鲲鹏 TaiShan-v110     ·     每组七轮，横线标出中位数", color=MUTED)
    handles = []
    for k, (label, key, color) in enumerate([("短句 · 12 字", "short", BLUE),
                                               ("长句 · 45 字", "long", RED)]):
        handles.append(Line2D([], [], marker="o", markersize=7, lw=0, color=color, label=label))
        for j, n in enumerate(THREADS):
            x = j + (k - .5) * .42
            values = [r["total_ns"]/1e9/(r["frames"]/SR)
                      for r in rows if r["key"]==key and r["threads"]==n]
            center = groups[f"{key}-{n}"]["rtf"]
            jitter = [x + .032 * (i - (len(values)-1)/2) for i in range(len(values))]
            ax.scatter(jitter, values, s=33, color=color, edgecolors="white", linewidth=.8, zorder=4)
            ax.hlines(center, x-.14, x+.14, color=color, lw=2.8, zorder=3)
            ax.annotate(f"{center:.3f}", (x,max(values)), xytext=(0,9), textcoords="offset points",
                        ha="center", color=color, fontsize=11, weight="bold")
    ax.grid(axis="y", color=GRID, lw=.85)
    ax.axhline(1, color=MUTED, lw=1.4, ls=(0,(5,4)))
    ax.text(-.4, .9, "实时线  RTF = 1", color=MUTED, fontsize=11, va="top")
    ax.set_ylim(0.5, max(d["rtf_max"] for d in groups.values())*1.18)
    ax.set_xlim(-.51, 3.51)
    ax.set_xticks(range(4), [str(n) for n in THREADS])
    ax.set_ylabel("实时率 RTF（越低越快）", labelpad=9)
    ax.set_xlabel("合成线程数", labelpad=6)
    ax.legend(handles=handles, loc="upper right", ncol=2, frameon=False,
              handletextpad=.2, columnspacing=1)
    fig.text(.05,.048, "每点代表一次完整请求。RTF = 从文本到内存 WAV 的耗时 ÷ 该次音频时长。", color=MUTED, fontsize=11)
    fig.savefig(path)
    plt.close(fig)


def cost_chart(groups, path):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.2))
    fig.subplots_adjust(left=.105, right=.97, bottom=.207, top=.72, wspace=.27)
    fig.text(.045, .91, "缩短等待时间，需要多少 CPU 时间？", fontsize=20, weight="bold")
    fig.text(.047, .845, "每组七轮取中位数，左右两图横轴量程不同。", color=MUTED)
    fig.legend(handles=[Patch(facecolor=BLUE, label="完整请求耗时"),
                        Patch(facecolor=RED, label="进程 CPU 时间")],
               loc="upper right", bbox_to_anchor=(.975,.956), frameon=False, ncol=2,
               handlelength=1.2, handletextpad=.5)
    for ax, key, label in zip(axes, ["short","long"], ["短句 · 12 字", "长句 · 45 字"]):
        ax.set_title(label, loc="left", pad=12, fontsize=14, color=INK, weight="bold")
        ax.grid(axis="x", color=GRID, lw=.85)
        for idx, (field, color) in enumerate([("total_s",BLUE),("cpu_s",RED)]):
            values = [groups[f"{key}-{n}"][field] for n in THREADS]
            pos = [i + (idx-.5)*.316 for i in range(4)]
            bars = ax.barh(pos, values, height=.265, color=color)
            ax.bar_label(bars, fmt="%.2f", padding=5, fontsize=10.7, color=color, weight="bold")
        ax.set_yticks(range(4), [f"{n} 线程" for n in THREADS])
        ax.invert_yaxis()
        ax.set_xlabel("时间（秒）", labelpad=5)
        ax.margins(x=.25)
    fig.text(.047,.046,"CPU 时间累加进程内各线程消耗，可超过实际等待时间。两项均不计模型加载和磁盘写入。", fontsize=11, color=MUTED)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--directory", type=Path, default=Path("measurements/formal"))
    p.add_argument("--out", type=Path, default=Path("assets"))
    args = p.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    meta, rows = validate(args.directory)
    if meta["rounds"] != 7:
        raise ValueError("These figures are designed for seven rounds")
    summary = describe(meta, rows)
    setup()
    rtf_chart(rows, summary["groups"], args.out/"rtf.png")
    cost_chart(summary["groups"], args.out/"cpu.png")
