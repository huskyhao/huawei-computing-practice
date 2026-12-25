"""Create the report figures from stored detections and recomputed statistics."""

from argparse import ArgumentParser
import os
from pathlib import Path
import matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt, font_manager
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter
import numpy as np
from PIL import Image
from plan import ROOT, VARIANTS, read
from quality import summarize as quality
from stats import summarize as timing

NAVY, SLATE, SOFT = "#142f46", "#485f70", "#d7e2e8"
BLUE, GREEN, CORAL, GOLD = "#255da8", "#007a6f", "#c4442d", "#a66900"
INK = {"nano": BLUE, "tiny": GREEN}
DATA = ROOT / "measurements"


def style():
    path = os.environ.get("CJK_FONT")
    if path:
        font_manager.fontManager.addfont(path)
        name = font_manager.FontProperties(fname=path).get_name()
    else:
        name = "Microsoft YaHei"
    font_manager.findfont(name, fallback_to_default=False)
    mpl.rcParams.update(
        {
            "font.family": name,
            "font.size": 12,
            "text.color": NAVY,
            "axes.labelcolor": SLATE,
            "axes.edgecolor": SOFT,
            "xtick.color": SLATE,
            "ytick.color": SLATE,
            "axes.titleweight": "bold",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "legend.frameon": False,
            "axes.unicode_minus": False,
            "figure.facecolor": "white",
        }
    )


def canvas(title, note, height=6.0):
    f = plt.figure(figsize=(12, height))
    f.text(0.046, 1 - 0.48 / height, title, fontsize=20, weight="bold")
    f.text(0.047, 1 - 0.86 / height, note, fontsize=12, color=SLATE)
    f.add_artist(
        Line2D([0.047, 0.963], [1 - 1.04 / height] * 2, transform=f.transFigure, color=SOFT, lw=1)
    )
    return f


def save(fig, path):
    fig.savefig(path, dpi=160, metadata={"Software": "Matplotlib"})
    plt.close(fig)
    print(path.name)


def examples(out):
    results = read(DATA / "check/report.json")
    fig = canvas(
        "同一张图，两份 OM 的检测结果",
        "Ascend310B1    /    左列 YOLOX-Nano，右列 YOLOX-Tiny    /    分数阈值 0.30，按类别做 NMS",
        10.2,
    )
    palette = {
        47: ("#00ecd5", "杯子"),
        67: ("#ffcc43", "餐桌"),
        50: ("#ff779f", "勺子"),
        17: ("#00ecd5", "猫"),
    }
    for row, key in enumerate(("coffee", "chelsea")):
        im = np.array(Image.open(ROOT / f"samples/{key}.png").convert("RGB"))
        h, w = im.shape[:2]
        for col, model in enumerate(VARIANTS):
            left = 0.046 + 0.465 * col
            bottom = (0.505, 0.083)[row]
            det = results[model]["images"][key]["boxes"]["npu"]
            ax = fig.add_axes([left, bottom, 0.44, 0.35])
            ax.imshow(im, extent=(0, w, h, 0))
            ax.set_xlim(-3, w + 3)
            ax.set_ylim(h + 3, -3)
            ax.set_axis_off()
            fig.text(
                left,
                bottom + 0.353,
                "YOLOX-" + model.title(),
                fontsize=14,
                weight="bold",
                color=INK[model],
            )
            for j, (cat, score, x1, y1, x2, y2) in enumerate(det):
                color, label = palette[cat]
                for stroke, width in (("#13202c", 3.9), (color, 2.25)):
                    ax.add_patch(
                        Rectangle(
                            (x1, y1), x2 - x1, y2 - y1, edgecolor=stroke, facecolor="none", lw=width
                        )
                    )
                anchor = left + 0.147 * j
                fig.add_artist(
                    Rectangle(
                        (anchor, bottom - 0.021),
                        0.012,
                        0.014,
                        transform=fig.transFigure,
                        facecolor=color,
                        edgecolor=NAVY,
                        lw=0.65,
                    )
                )
                fig.text(anchor + 0.017, bottom - 0.022, f"{label}  {score:.3f}", fontsize=11.7)
    fig.text(
        0.046,
        0.017,
        "样图来自 scikit-image，Coffee 与 Chelsea 均为 CC0。框坐标已映射到原图，分数保留三位小数。",
        fontsize=10.8,
        color=SLATE,
    )
    save(fig, out / "examples.png")


def lines(ax, horizontal=False):
    ax.set_axisbelow(True)
    ax.grid(axis="x" if horizontal else "y", color=SOFT, alpha=0.8, lw=0.9)
    ax.tick_params(length=0, pad=7)
    ax.spines["left"].set_visible(False)


def metrics(out, summary):
    fig = canvas(
        "检测阈值与目标大小如何影响结果",
        "COCO val2017 全部 5,000 张图    /    NPU 单图推理，匹配 IoU ≥ 0.50    /    采用微平均",
        6.2,
    )
    a, b = fig.add_axes([0.107, 0.22, 0.34, 0.493]), fig.add_axes([0.583, 0.22, 0.375, 0.493])
    a.set_title("三个分数阈值下的查准率与召回率", loc="left", pad=17, fontsize=13.2)
    a.set_xlabel("召回率", labelpad=8)
    a.set_ylabel("查准率", labelpad=4)
    b.set_title("分数阈值固定为 0.30 时的召回率", loc="left", pad=17, fontsize=13.2)
    lines(a)
    lines(b)
    a.xaxis.set_major_formatter(PercentFormatter(1, 0))
    a.yaxis.set_major_formatter(PercentFormatter(1, 0))
    b.yaxis.set_major_formatter(PercentFormatter(1, 0))
    for j, m in enumerate(VARIANTS):
        d = summary["models"][m + "_npu"]
        vals = [d[f"{s:.2f}/0.50"] for s in (0.1, 0.3, 0.5)]
        x, y = ([r[k] for r in vals] for k in ("recall", "precision"))
        a.plot(x, y, color=INK[m], label=m.title(), marker=("o", "s")[j], markersize=8, lw=2.4)
        for s, v, z in zip((0.1, 0.3, 0.5), x, y):
            a.annotate(
                f"{s:.2f}",
                (v, z),
                xytext=((-12, -17) if not j else (0, 10)),
                textcoords="offset points",
                fontsize=10.3,
                color=INK[m],
                ha="center",
            )
        heights = [vals[1]["by_area"][s]["recall"] for s in ("small", "medium", "large")]
        bars = b.bar(np.arange(3) + (0.19 if j else -0.19), heights, width=0.34, color=INK[m])
        b.bar_label(bars, [f"{v * 100:.1f}" for v in heights], color=INK[m], padding=3, fontsize=11.5)
    a.margins(x=0.14, y=0.25)
    b.set_ylim(0, 0.94)
    b.set_xticks(range(3), ["小目标", "中目标", "大目标"])
    fig.legend(
        *a.get_legend_handles_labels(),
        loc="lower left",
        bbox_to_anchor=(0.035, 0.008),
        ncol=2,
        fontsize=11,
    )
    fig.text(
        0.357,
        0.042,
        "折线旁标注分数阈值。按标注面积分组，边界为 32² 和 96² 像素。",
        fontsize=10.8,
        color=SLATE,
    )
    save(fig, out / "quality.png")


def latency(out, summary):
    d = summary["configs"]
    fig = canvas(
        "调用加速之后，整张图还要花多少时间",
        "每组 48 张 JPEG × 9 轮    /    左图按逐图总时间取中位数，右图使用可相加的阶段均值",
        6.35,
    )
    a = fig.add_axes([0.128, 0.215, 0.34, 0.49])
    b = fig.add_axes([0.596, 0.29, 0.36, 0.39])
    a.set_title("端到端 P50（毫秒）", loc="left", pad=16, fontsize=14)
    b.set_title("NPU 路径的平均耗时（毫秒）", loc="left", pad=26, fontsize=14)
    lines(a, True)
    lines(b, True)
    keys = [m + "_" + s for m in VARIANTS for s in ("cpu1", "cpu3", "npu")]
    y = np.array([5.3, 4.3, 3.3, 2, 1, 0])
    values = [d[k]["p50_ms"] for k in keys]
    bars = a.barh(y, values, height=0.63, color=["#9aafc3", BLUE, GREEN] * 2)
    a.bar_label(bars, fmt="%.2f", padding=5, fontsize=10.8)
    a.set_yticks(
        y,
        [
            "Nano · 1 线程",
            "Nano · 3 线程",
            "Nano · NPU",
            "Tiny · 1 线程",
            "Tiny · 3 线程",
            "Tiny · NPU",
        ],
    )
    a.set_xlim(0, max(values) * 1.31)
    stages = [
        ("解码", ["decode"], "#566c85"),
        ("预处理", ["pre"], "#cc8030"),
        ("输入与输出", ["feed", "read"], "#8a61aa"),
        ("同步执行", ["infer"], GREEN),
        ("后处理", ["post"], "#b94949"),
    ]
    left = np.zeros(2)
    for label, fields, c in stages:
        vals = [sum(d[m + "_npu"]["stages_ms"][s] for s in fields) for m in VARIANTS]
        b.barh([1, 0], vals, left=left, height=0.5, label=label, color=c)
        for k, v in enumerate(vals):
            if v >= max(d[m + "_npu"]["mean_ms"] for m in VARIANTS) * 0.14:
                b.text(
                    left[k] + v / 2,
                    1 - k,
                    f"{v:.1f}",
                    ha="center",
                    va="center",
                    color="white",
                    weight="bold",
                    fontsize=10,
                )
        left += vals
    for k, v in enumerate(left):
        b.text(v + 0.15, 1 - k, f"{v:.2f}", va="center", fontsize=11)
    b.set_xlim(0, max(left) * 1.22)
    b.set_ylim(-0.47, 1.47)
    b.set_yticks([1, 0], ["Nano", "Tiny"])
    b.legend(
        ncol=3,
        loc="upper center",
        bbox_to_anchor=(0.45, -0.135),
        columnspacing=1.1,
        fontsize=10.4,
        handlelength=1.05,
    )
    fig.text(
        0.046,
        0.05,
        "CPU 使用 ONNX Runtime，NPU 使用 pyACL。端到端从内存中的 JPEG 到检测框列表，未计加载、读盘与绘制。",
        color=SLATE,
        fontsize=11.1,
    )
    save(fig, out / "latency.png")


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("--out", type=Path, default=ROOT / "assets")
    cli.add_argument("--examples-only", action="store_true")
    opt = cli.parse_args()
    style()
    opt.out.mkdir(parents=True, exist_ok=True)
    examples(opt.out)
    if not opt.examples_only:
        metrics(opt.out, quality(DATA / "quality"))
        latency(opt.out, timing(DATA / "formal", DATA / "quality"))
