"""Render measured throughput and paired ratios from verified raw CSVs."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, findfont
from matplotlib.patches import Rectangle

from analyze import ROOT, analyze

def chosen_font():
    if "CJK_FONT" in os.environ:
        return os.environ["CJK_FONT"]
    for name in ("Microsoft YaHei", "Source Han Sans CN", "Noto Sans CJK SC", "SimHei"):
        try:
            return findfont(FontProperties(family=name), fallback_to_default=False)
        except ValueError:
            pass
    raise SystemExit("Set CJK_FONT to the path of a Chinese .ttf or .ttc font.")


font = chosen_font()
navy, teal, ink, gray = "#28486E", "#00947D", "#182D43", "#506579"
regular = analyze("formal", False, "formal")[0]["lengths"]
fixed = analyze("fixed64", True, "formal")[0]["lengths"]
labels = ["64 B", "1,500 B", "4 KiB", "64 KiB", "64 B 定长"]
cells = [*regular.values(), fixed["64"]]
fig, ax = plt.subplots(figsize=(11.2, 7.3), dpi=170)
fig.patch.set_facecolor("white")
fig.subplots_adjust(left=.185, right=.795, top=.78, bottom=.15)


def label(x, y, text, size=12, color=ink, bold=False, align="left"):
    fig.text(x, y, text, ha=align, va="center", color=color,
             fontproperties=FontProperties(fname=font, size=size,
                                           weight="bold" if bold else "normal"))


label(.04, .94, "不同包长下鲲鹏单核 CRC32 校验吞吐量对比", 20, ink, True)
label(.04, .871, "吞吐量中位数（GB/s）", 13, gray)
for pos, name, color in [(.33, "逐包处理（四次展开）", navy), (.62, "四包交错处理", teal)]:
    fig.add_artist(Rectangle((pos, .862), .021, .018, color=color,
                             transform=fig.transFigure))
    label(pos+.03, .871, name, 13, ink)
label(.16, .815, "每包长度", 12, gray, align="right")
label(.894, .815, "交错 / 逐包", 12, gray, align="center")
ax.set_xlim(0, 24)
ax.set_ylim(-.5, 4.5)
ax.set_yticks([])
ax.set_xticks([0, 5, 10, 15, 20])
ax.tick_params(axis="x", colors=gray, length=0, labelsize=11, pad=8)
ax.set_axisbelow(True)
ax.xaxis.grid(color="#E2EAF1", linewidth=.85)
for spine in ax.spines.values():
    spine.set_visible(False)
for idx, (name, data) in enumerate(zip(labels, cells)):
    ypos = 4 - idx
    yfig = .15 + (.5 + ypos)*.63/5
    if idx == 4:
        fig.add_artist(Rectangle((.025, yfig-.061), .95, .122, color="#F0F6F8",
                                 transform=fig.transFigure, zorder=-10))
    label(.16, yfig, name, 14, ink, True, "right")
    for m, offset, color in (("serial4", .166, navy), ("interleave4", -.166, teal)):
        t = data["throughput"][m]["wall"]["median"]
        ax.barh(ypos + offset, t, height=.255, color=color)
        ax.text(t+.28, ypos+offset, f"{t:.2f}", va="center", color=color,
                fontsize=12, fontweight="bold")
    ratio = data["paired"]["interleave4/serial4"]["wall"]["median"]
    label(.894, yfig, f"{ratio:.3f} ×", 15, teal if ratio > 1 else navy, True, "center")
ax.patch.set_alpha(0)
label(.04, .069, "每组测量 11 轮，重复读取同一组数据。右侧为各轮交错处理与逐包处理的吞吐量比值的中位数。", 11, gray)
label(.04, .031, "前四组使用通用函数。最后一组在两种实现中均增加了固定包长为 64 字节的分支。", 11, gray)
out = ROOT / "assets" / "crc32.png"
out.parent.mkdir(exist_ok=True)
fig.savefig(out, facecolor=fig.get_facecolor(), metadata={"Software": "Matplotlib"})
print(out.name)
