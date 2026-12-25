"""All figures are regenerated from the corresponding raw paired measurements."""

import argparse
import csv
import os
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt, font_manager
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, PercentFormatter
import numpy as np

from common import ROOT, MODELS, THREADS, RATE
from dispatch_stats import summarize as dispatch_summary
from score import items
from score import summarize as quality
from stats import summarize as latency
from workers_stats import summarize as parallel

BASE = ROOT / "measurements"
INK, SLATE, LINE = "#142e49", "#4b5f72", "#d6dfe6"
COLORS = ["#3d54a5", "#007c68"]
WARM = "#bb592f"


def style():
    path = os.environ.get("CJK_FONT")
    if path:
        font_manager.fontManager.addfont(path)
        face = font_manager.FontProperties(fname=path).get_name()
    else:
        face = "Microsoft YaHei"
    font_manager.findfont(face, fallback_to_default=False)
    mpl.rcParams.update(
        {
            "font.family": face,
            "font.size": 12,
            "axes.titleweight": "bold",
            "axes.labelcolor": SLATE,
            "text.color": INK,
            "xtick.color": SLATE,
            "ytick.color": SLATE,
            "axes.edgecolor": LINE,
            "axes.spines.right": False,
            "axes.spines.top": False,
            "axes.spines.left": False,
            "axes.unicode_minus": False,
            "legend.frameon": False,
            "figure.facecolor": "white",
        }
    )


def chart(title, desc, left, right, foot):
    f = plt.figure(figsize=(12, 6.2))
    f.text(0.047, 0.919, title, fontsize=20, weight="bold")
    f.text(0.048, 0.858, desc, color=SLATE, fontsize=12)
    f.add_artist(Line2D([0.048, 0.96], [0.83, 0.83], transform=f.transFigure, color=LINE))
    a, b = [f.add_axes(box) for box in ([0.093, 0.225, 0.371, 0.465], [0.585, 0.225, 0.37, 0.465])]
    for ax, label in zip((a, b), (left, right)):
        ax.set_title(label, loc="left", pad=18, fontsize=14)
        ax.set_axisbelow(True)
        ax.grid(axis="y", lw=0.85, color=LINE)
        ax.tick_params(length=0, pad=7)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    f.text(0.047, 0.043, foot, fontsize=11.1, color=SLATE)
    return f, a, b


def save(f, path):
    f.savefig(path, dpi=155, metadata={"Software": "Matplotlib"})
    plt.close(f)
    print(path.name)


def accuracy(out):
    score = quality(BASE / "quality")
    f, a, b = chart(
        "字错率接近，逐句变化仍然可见",
        "SenseVoiceSmall   /   FLEURS 普通话测试集   /   两份模型使用相同的 945 条录音",
        "按参考文本分组的字错率",
        "量化后的编辑距离变化（条）",
        "按归一化后的字符计分。混合组含数字或汉字范围以外的字符。编辑距离相同仍可能转写成不同文字。",
    )
    x = np.arange(3)
    for i, m in enumerate(MODELS):
        vals = [score[k][m]["cer"] for k in ("all", "han", "mixed")]
        bars = a.bar(x + (i - 0.5) * 0.38, vals, width=0.345, color=COLORS[i], label=m.upper())
        a.bar_label(bars, [f"{v:.2f}" for v in vals], color=COLORS[i], fontsize=10.8, padding=4)
    a.set_ylim(0, 20)
    a.yaxis.set_major_formatter(PercentFormatter(100, 0))
    a.legend(loc="upper left", fontsize=10.8, handlelength=1)
    a.set_xticks(x, ["全部\n945 条", "纯汉字\n654 条", "混合\n291 条"])
    counts = [score["all"][k] for k in ("improved", "tied", "worse")]
    bars = b.bar(x, counts, color=[COLORS[1], "#748ba2", WARM], width=0.62)
    b.bar_label(bars, [str(v) for v in counts], padding=5, weight="bold")
    b.set_ylim(0, 970)
    b.set_xticks(x, ["错误减少", "相同", "错误增加"])
    save(f, out / "accuracy.png")


def threads(out):
    stats = latency(BASE / "formal", BASE / "quality")["configs"]
    f, a, b = chart(
        "增加推理线程，响应时间与 CPU 成本如何变化",
        "TaiShan-v110   /   16 条录音 × 7 轮   /   单次处理一条，两个模型使用相同的 CPU 集合",
        "实时率 RTF（秒 / 音频秒，对数轴）",
        "进程 CPU 时间（秒 / 音频秒）",
        "折线按全部请求累计计算，左图纵轴每格翻倍。每一档的 CPU 预算和输入音频相同，两图均为数值越低越好。",
    )
    x = np.arange(len(THREADS))
    for j, model in enumerate(MODELS):
        c = COLORS[j]
        points = [stats[f"{model}_{n}"] for n in THREADS]
        for ax, key in ((a, "rtf"), (b, "cpu_rtf")):
            y = np.array([s[key] for s in points])
            ax.plot(x, y, lw=2.7, color=c, marker=("o", "s")[j], label=model.upper(), ms=7)
            for k, (i, v) in enumerate(zip(x, y)):
                if ax is a:
                    shift = ((8 if k < 4 else 0), 12) if j == 0 else ((-6 if k else 0), -19)
                elif j == 0:
                    shift = (0, 10)
                else:
                    shift = (0, -18)
                ax.annotate(
                    f"{v:.3f}",
                    (i, v),
                    xytext=shift,
                    textcoords="offset points",
                    ha="center",
                    fontsize=10.4,
                    color=c,
                    weight="bold",
                )
            ax.set_xticks(x, [str(n) for n in THREADS])
            ax.set_xlabel("算子内线程数", labelpad=6)
            ax.set_xlim(-0.34, 4.34)
    a.set_yscale("log", base=2)
    marks = [0.02, 0.04, 0.08, 0.16, 0.32]
    a.set_yticks(marks, [f"{v:.2f}" for v in marks])
    a.set_ylim(0.014, max(v["max_rtf"] for v in stats.values()) * 1.55)
    b.set_ylim(0, max(v["cpu_rtf"] for v in stats.values()) * 1.21)
    a.legend(loc="upper right", fontsize=11)
    save(f, out / "threads.png")


def queue(out):
    r = list(parallel(BASE / "workers", BASE / "quality").values())
    f, a, b = chart(
        "固定 16 个核心，改变转写任务的分配方式",
        "动态 INT8   /   32 个离线任务同时入队，每批 373.48 秒音频   /   每种分配实测 5 轮",
        "整批吞吐（音频秒 / 墙钟秒）",
        "整批完成时间（秒）",
        "横轴为进程数 × 每进程线程数。柱高为五轮中位数，圆点为各轮实测。吞吐越高越好，完成时间越短越好。",
    )
    x = np.arange(len(r))
    for ax, key, single, c in (
        (a, "throughput", "throughput", COLORS[1]),
        (b, "batch_s", "elapsed_s", COLORS[0]),
    ):
        y = [s[key] for s in r]
        ax.bar(x, y, color=c, width=0.62, alpha=0.85)
        high = 0
        for k, row in enumerate(r):
            vals = [item[single] for item in row["batches"]]
            high = max(high, max(vals))
            ax.scatter(
                k + np.linspace(-0.19, 0.19, len(vals)),
                vals,
                s=27,
                edgecolors=c,
                facecolors="white",
                linewidth=1.35,
                zorder=5,
            )
            ax.annotate(
                f"{row[key]:.2f}",
                (k, max(vals)),
                xytext=(0, 10),
                textcoords="offset points",
                ha="center",
                color=c,
                weight="bold",
            )
        ax.set_ylim(0, high * 1.25)
        ax.set_xticks(x, [f"{p['workers']} × {p['threads']}" for p in r])
    save(f, out / "workers.png")


def dispatch(out):
    folder = BASE / "dispatch"
    study = dispatch_summary(folder, BASE / "quality")["16"]["policies"]
    lengths = {v["id"]: v["samples"] / RATE for v in items(BASE / "quality")}
    with (folder / "jobs.csv").open(encoding="utf-8", newline="") as h:
        jobs = [v for v in csv.DictReader(h) if v["round"] == "0" and v["workers"] == "16"]
    assert len(jobs) == 64
    elapsed = {p: s["batches"][0]["seconds"] for p, s in study.items()}
    f = plt.figure(figsize=(12, 7.0))
    f.text(0.047, 0.923, "同一批 32 条录音，工作进程何时完成最后一条", fontsize=20, weight="bold")
    f.text(
        0.048,
        0.865,
        "16 进程 × 1 线程    /    首轮实测时间线    /    每段为一条任务，白色分隔线标记任务切换",
        color=SLATE,
    )
    f.add_artist(Line2D([0.048, 0.96], [0.838, 0.838], transform=f.transFigure, color=LINE))
    for j, (p, name) in enumerate((("random", "随机入队"), ("longest", "长音频优先"))):
        ax = f.add_axes([0.092 + j * 0.469, 0.2, 0.399, 0.53])
        ax.set_title(f"{name}    {elapsed[p]:.3f} 秒", fontsize=14, loc="left", pad=17)
        ax.set_axisbelow(True)
        ax.grid(axis="x", lw=0.85, color=LINE)
        for v in jobs:
            if v["policy"] != p:
                continue
            left, right = (int(v[k]) / 1e9 for k in ("begin", "end"))
            color = COLORS[int(lengths[int(v["id"])] >= 12)]
            ax.barh(
                int(v["rank"]) + 1,
                right - left,
                left=left,
                height=0.82,
                color=color,
                edgecolor="white",
                linewidth=0.95,
            )
        ax.axvline(elapsed[p], color=WARM, lw=1.4, ls="--")
        ax.set_xlim(0, max(elapsed.values()) * 1.04)
        ax.set_ylim(16.65, 0.35)
        ax.set_yticks(range(1, 17))
        ax.set_xlabel("从首条入队起计时（秒）", labelpad=7)
        if not j:
            ax.set_ylabel("进程编号", labelpad=7)
        ax.tick_params(length=0, pad=6, labelsize=10.3)
    f.legend(
        handles=[
            Line2D([], [], color=COLORS[0], lw=7, label="音频时长 < 12 秒"),
            Line2D([], [], color=COLORS[1], lw=7, label="音频时长 ≥ 12 秒"),
            Line2D([], [], color=WARM, lw=1.6, ls="--", label="主进程收到全部结果"),
        ],
        loc="lower center",
        bbox_to_anchor=(0.5, 0.017),
        ncol=3,
        fontsize=11,
    )
    save(f, out / "dispatch.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "assets")
    parser.add_argument("--accuracy-only", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    style()
    accuracy(args.out)
    if not args.accuracy_only:
        threads(args.out)
        queue(args.out)
        dispatch(args.out)
