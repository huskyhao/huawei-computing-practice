"""Rebuild the figure from the two verified experimental CSVs."""
from pathlib import Path
import os
import sys

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties, findfont
from matplotlib.patches import Rectangle

from analyze import ROOT, analyze


def choose_font():
    if "CJK_FONT" in os.environ:
        return os.environ["CJK_FONT"]
    for name in ("Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans CN", "SimHei"):
        try:
            return findfont(FontProperties(family=name), fallback_to_default=False)
        except ValueError:
            pass
    raise SystemExit("Set CJK_FONT to the path of a Chinese font")


font = choose_font()
main = analyze("formal")[0]["data"]["4194304"]["auto"]
order = analyze("order")[0]["data"]["4194304"]
ink, gray = "#132C42", "#485F72"
blue, teal = "#315C97", "#008470"
fig = plt.figure(figsize=(10.5,7.35), dpi=180)
fig.patch.set_facecolor("white")


def label(x,y,s,size=12,color=ink,ha="left"):
    fig.text(x,y,s,va="center",ha=ha,color=color,
             fontproperties=FontProperties(fname=font,size=size))


label(.035,.944,"鲲鹏单核扫描耗时与每条记录读取的字段数",20)
label(.035,.876,"完整数据 128 MiB   /   允许 GCC 自动向量化   /   纳秒每条，越短越快",12,gray)
for x,name,col in [(.04,"AoS  按记录存放",blue),(.30,"SoA  按字段存放",teal)]:
    fig.add_artist(Rectangle((x,.803),.024,.018,color=col,transform=fig.transFigure))
    label(x+.035,.811,name,12,col)
label(.888,.810,"SoA / AoS",12,gray,"center")
label(.888,.780,"相对速度",10,gray,"center")


def group(bottom, height, title, data):
    ax = fig.add_axes([.205,bottom,.57,height])
    n = len(data)
    ax.set_xlim(0,9.55)
    ax.set_ylim(-.5,n-.5)
    ax.set_yticks([])
    ax.set_xticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.patch.set_alpha(0)
    for x in (0,2,4,6,8):
        ax.axvline(x,color="#DEE5EA",lw=.8,zorder=0)
    label(.035,bottom+height+.024,title,12,gray)
    for i,(name,metrics) in enumerate(data):
        y=n-1-i
        frac=bottom+(y+.5)*height/n
        label(.178,frac,name,13,ink,"right")
        for dy,layout,color in ((.17,"aos",blue),(-.17,"soa",teal)):
            t=metrics[layout]["median"]
            ax.barh(y+dy,t,height=.26,color=color)
            ax.text(t+.13,y+dy,f"{t:.3f}",va="center",color=color,fontsize=11)
        ratio=metrics["soa_speedup"]["median"]
        label(.888,frac,f"{ratio:.3f} ×",14,ink,"center")


group(.352,.368,"主实验   ·   逐条读取记录",[(k+" 个字段",main[k]["wall"]) for k in main])
group(.105,.184,"独立对照   ·   全部 8 个字段求和",[
    ("逐条读取", order["record"]["8"]["wall"]),
    ("按地址连续读", order["flat"]["8"]["wall"])])
fig.add_artist(plt.Line2D([.035,.963],[.345,.345],color="#C7D3DD",lw=1))
label(.035,.057,"条形为 11 轮耗时中位数。右侧为同轮 AoS 耗时除以 SoA 耗时的中位数，大于 1 表示 SoA 更快。",10.8,gray)
label(.035,.023,"两组分别运行，系统负载有变化。比较遍历顺序时只使用独立对照组。",10.8,gray)
out = ROOT / "assets" / "aos-soa.png"
out.parent.mkdir(exist_ok=True)
fig.savefig(out,metadata={"Software":"Matplotlib"})
print(out.name)
