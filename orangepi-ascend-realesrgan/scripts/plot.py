"""Draw latency and reference-quality panels from the published records."""
import argparse
from math import log10
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import matplotlib.pyplot as plt
import numpy as np

from analysis import report
from images import fonts
from records import BACKENDS,STAGES,lines
from plan import PADS,PHOTOS

INK="#122f40"
GRAY="#4a6272"
GREEN="#00786f"
BLUE="#385692"
ORANGE="#c15829"
GRID="#dbe4e8"


def configure():
    path=fonts()
    font_manager.fontManager.addfont(path)
    mpl.rcParams.update({"font.family":font_manager.FontProperties(fname=path).get_name(),
        "font.size":12,"text.color":INK,"axes.labelcolor":GRAY,"xtick.color":GRAY,
        "ytick.color":INK,"xtick.major.size":0,"ytick.major.size":0,"xtick.major.pad":8,"ytick.major.pad":8,
        "axes.spines.left":False,"axes.spines.top":False,"axes.spines.right":False,
        "axes.spines.bottom":False,"axes.unicode_minus":False,"legend.frameon":False,
        "savefig.facecolor":"white","figure.facecolor":"white"})


def save(fig,path):
    fig.savefig(path,dpi=140,metadata={"Software":"Matplotlib"})
    plt.close(fig)


def latency(stats,dest):
    fig,axes=plt.subplots(1,2,figsize=(12,7.2))
    fig.subplots_adjust(left=.078,right=.965,bottom=.225,top=.742,wspace=.22)
    fig.text(.046,.948,"分块边缘多读多少，整张图要花多久",fontsize=21,weight="bold",va="top")
    fig.text(.046,.854,"实线为 P50，虚线为 P95   /   每档板卡图 24 次，自然图 192 次",color=GRAY,fontsize=12)
    fig.legend(handles=[Line2D([],[],color=c,marker=m,ms=7,lw=2.4,label=s) for c,m,s in
               ((GREEN,"o","板卡图"),(BLUE,"s","自然图"))],loc="upper right",bbox_to_anchor=(.965,.956),ncol=2)
    for i,b in enumerate(BACKENDS):
        ax=axes[i]
        ax.set_title(("CPU  ·  秒" if b=="cpu" else "NPU  ·  毫秒"),loc="left",fontsize=15,weight="bold",pad=14)
        ax.set_axisbelow(True)
        ax.grid(axis="y",color=GRID,lw=.9)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=6))
        top=0
        for scenario,color,marker in (("board",GREEN,"o"),("photos",BLUE,"s")):
            cells=[stats[f"{scenario}.{b}.{p}"]["ms"] for p in PADS]
            for field in ("p95","median"):
                values=[c[field]/(1000 if b=="cpu" else 1) for c in cells]
                top=max(top,max(values))
                ax.plot(PADS,values,marker=marker,markersize=6.5 if field=="median" else 4.5,
                        color=color,lw=2.6 if field=="median" else 1.5,
                        alpha=1 if field=="median" else .72,markerfacecolor=color if field=="median" else "white",
                        linestyle="-" if field=="median" else (0,(4,3)))
        ax.set_xticks(PADS)
        ax.set_xlabel("每边上下文（输入像素）",labelpad=10)
        ax.set_ylim(0,top*1.12)
        ax.set_xlim(-2,34)
    fig.text(.046,.05,"纵轴单位不同。两边均从内存中的 PNG 解码开始，到编码新 PNG 结束，不含模型准备、磁盘读写和结果校验。",fontsize=11,color=GRAY)
    save(fig,dest/"latency.png")


def stages(stats,dest):
    # Stack aggregate time fractions, never add independently computed stage medians.
    fig,axes=plt.subplots(2,1,figsize=(12,7.4))
    fig.subplots_adjust(left=.177,right=.953,bottom=.17,top=.697,hspace=.58)
    fig.text(.047,.93,"同板 CPU 与 NPU 的整图耗时构成",fontsize=21,weight="bold")
    fig.text(.047,.866,"每边额外读 16 像素   /   各阶段累计用时 ÷ 该组累计整图用时",color=GRAY,fontsize=12)
    parts=[(("decode","tile"),"解码和切块","#567ab1"),(("copy_in","copy_out"),"输入与输出拷贝","#c98337"),
           (("execute",),"同步推理",GREEN),(("stitch",),"裁剪与拼接","#905787"),
           (("encode",),"PNG 编码","#254259"),(("other",),"其他","#bdcbd2")]
    for i,scenario in enumerate(("board","photos")):
        ax=axes[i]
        ax.set_title("板卡图  ·  320 × 240" if i==0 else "自然图  ·  256 × 192",loc="left",pad=11,weight="bold")
        left=np.zeros(2)
        for fields,label,color in parts:
            values=np.array([sum(stats[f"{scenario}.{b}.16"]["share"][f] for f in fields) for b in BACKENDS])
            ax.barh([1,0],values,left=left,height=.64,color=color,label=label)
            for y,n in enumerate(values):
                if n>7:
                    ax.text(left[y]+n/2,1-y,f"{n:.1f}%",ha="center",va="center",color="white",weight="bold",fontsize=10)
            left+=values
        assert np.allclose(left,100)
        ax.set_yticks([1,0],["CPU","NPU"])
        ax.set_xlim(0,100)
        ax.set_xticks([0,25,50,75,100],[f"{x}%" for x in (0,25,50,75,100)])
    fig.legend(*axes[0].get_legend_handles_labels(),loc="center",bbox_to_anchor=(.5,.793),ncol=6,fontsize=10.5,
               handlelength=1.2,columnspacing=1.5)
    fig.text(.047,.052,"CPU 路径不单列设备拷贝。NPU 路径同时统计构造输入字节串、设备内复制和输出转为 Python 字节串的时间。",color=GRAY,fontsize=11)
    save(fig,dest/"stages.png")


def fidelity(rows,dest):
    fig,axes=plt.subplots(1,2,figsize=(11.5,9.3))
    fig.subplots_adjust(left=.114,right=.956,bottom=.126,top=.798,wspace=.20)
    fig.text(.046,.932,"和高清参考图相比，24 张自然图各有什么变化",fontsize=20,weight="bold")
    fig.text(.046,.875,"每张图均为 NPU（pad = 16）减双三次插值，正值表示该项指标提高",color=GRAY,fontsize=12)
    data={(r["name"],r["backend"],str(r["key"])):r for r in rows}
    for j,ax in enumerate(axes):
        fn=(lambda x:10*log10(255**2*x["count"]/x["sse"])) if j==0 else (lambda x:x["ssim"])
        dx=np.array([fn(data[n,"npu","16"])-fn(data[n,"bicubic","full"]) for n in PHOTOS])
        y=np.arange(len(PHOTOS))
        colors=np.where(dx>=0,GREEN,ORANGE)
        ax.axvline(0,color=GRAY,lw=1)
        ax.hlines(y,0,dx,colors=colors,lw=2)
        ax.scatter(dx,y,c=colors,s=36,zorder=2)
        ax.set_ylim(len(PHOTOS)-.35,-.65)
        ax.grid(axis="x",color=GRID,lw=.8)
        ax.set_axisbelow(True)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=6))
        ax.set_yticks(y,PHOTOS if not j else [""]*len(y),fontsize=9.5)
        ax.set_title("PSNR 差值（dB）" if not j else "SSIM 差值",loc="left",fontsize=14,weight="bold",pad=13)
    fig.text(.046,.04,"各点对应一个独立来源，均由已知参考图双三次降采样得到。全图 RGB 逐通道比较，编号与原始记录相同。",fontsize=11,color=GRAY)
    save(fig,dest/"quality.png")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    configure()
    summary=report()
    args.out.mkdir(parents=True,exist_ok=True)
    latency(summary["timing"],args.out)
    stages(summary["timing"],args.out)
    fidelity(lines("quality.jsonl"),args.out)
    print("charts",args.out)
