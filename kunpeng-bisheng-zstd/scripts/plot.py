"""Recompute plots from the recorded runs. Set CJK_FONT to a Chinese font file on Linux."""
import argparse
import json
import os
from pathlib import Path
import math

import matplotlib as mpl
mpl.use("Agg")
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import matplotlib.pyplot as plt
import numpy as np

from config import SETS,TOOLS,WORKERS
from records import artifacts,lines,traces
from analysis import report,series

INK="#142e43"
GRAY="#506578"
GRID="#dbe4ea"
COLORS={"gcc":"#355887","bs":"#008372"}
LABELS={"gcc":"GCC 14.3","bs":"毕昇 4.2"}
CORPUS={"source":"源码","objects":"目标文件"}
MARKERS={"gcc":"o","bs":"D"}


def configure():
    for name in (os.getenv("CJK_FONT"),"C:/Windows/Fonts/msyh.ttc",
                 "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        if name and Path(name).is_file():
            font_manager.fontManager.addfont(name)
            font=font_manager.FontProperties(fname=name).get_name()
            break
    else:
        raise RuntimeError("Set CJK_FONT to a Chinese TTF or TTC font")
    mpl.rcParams.update({"font.family":font,"font.size":12,"text.color":INK,
        "axes.labelcolor":GRAY,"xtick.color":GRAY,"ytick.color":INK,"axes.unicode_minus":False,
        "xtick.major.size":0,"ytick.major.size":0,"xtick.major.pad":8,"ytick.major.pad":8,
        "axes.spines.left":False,"axes.spines.top":False,"axes.spines.right":False,
        "axes.spines.bottom":False,"savefig.facecolor":"white","figure.facecolor":"white",
        "legend.frameon":False,"lines.solid_capstyle":"round"})


def header(fig,title,subtitle,legend=True):
    fig.text(.045,.953,title,size=22,weight="bold",va="top")
    fig.text(.045,.883 if fig.get_figheight()<9 else .899,subtitle,color=GRAY,size=12,va="top")
    if legend:
        handles=[Line2D([],[],color=COLORS[t],lw=2.4,marker=MARKERS[t],ms=7,label=LABELS[t]) for t in TOOLS]
        fig.legend(handles=handles,loc="upper right",bbox_to_anchor=(.967,.961),ncol=2,columnspacing=1.5,fontsize=12)


def grid(ax,dim="y"):
    ax.set_axisbelow(True)
    ax.grid(True,axis=dim,color=GRID,lw=.85)
    (ax.yaxis if dim=="y" else ax.xaxis).set_major_locator(MaxNLocator(nbins=5,steps=[1,2,2.5,5,10]))


def save(fig,dest,name):
    fig.savefig(dest/(name+".png"),dpi=140,metadata={"Software":"Matplotlib"})
    plt.close(fig)


def build(data,raw,dest):
    fig,axes=plt.subplots(1,2,figsize=(12,7.1))
    fig.subplots_adjust(left=.134,right=.968,bottom=.144,top=.739,wspace=.16)
    header(fig,"Zstandard 全量构建成本","每组 5 次干净构建   /   横条为中位数，短线标出每次测量值")
    cells=[(2,1),(3,1),(2,8),(3,8)]
    for i,(field,attr,title) in enumerate([("seconds","wall_ns","墙钟时间（秒）"),("cpu_s","cpu_ns","累计 CPU 时间（秒）")]):
        ax=axes[i]
        grid(ax,"x")
        ax.set_title(title,loc="left",weight="bold",fontsize=14,pad=15)
        peak=0
        for j,(opt,jobs) in enumerate(cells):
            for tool,offset in zip(TOOLS,(-.164,.164)):
                val=data[f"O{opt}.j{jobs}"][tool][field]["median"]
                all_values=[r[attr]/1e9 for r in raw if (r["opt"],r["jobs"],r["tool"])==(opt,jobs,tool)]
                peak=max(peak,*all_values)
                y=j+offset
                ax.barh(y,val,height=.252,color=COLORS[tool],zorder=2)
                ax.scatter(all_values,[y]*len(all_values),marker="|",s=72,color=INK,alpha=.7,lw=1,zorder=3)
                ax.annotate(f"{val:.3f}",xy=(max(all_values),y),xytext=(6,0),textcoords="offset points",
                            color=COLORS[tool],fontsize=10.5,weight="bold",va="center")
        ax.set_yticks(range(4),[f"-O{o}  -j{j}" for o,j in cells] if i==0 else [""]*4)
        ax.set_ylim(3.5,-.5)
        ax.set_xlim(0,peak*1.19)
        ax.axhline(1.5,color=GRID,lw=1.5)
    fig.text(.045,.04,"同一组 8 个物理核，均在 NUMA 节点 0。CPU 时间累加各进程的用户态和内核态用时。",color=GRAY,fontsize=11)
    save(fig,dest,"build")


def scaling(data,dest):
    fig,axes=plt.subplots(2,2,figsize=(12,10.2))
    fig.subplots_adjust(left=.084,right=.966,bottom=.119,top=.792,hspace=.43,wspace=.205)
    header(fig,"压缩吞吐随工作线程数的变化","两套程序均用 -O3 和压缩级别 3   /   点为 11 次中位数，竖线为第 25 至 75 百分位")
    xs=np.arange(len(WORKERS))
    for i,path in enumerate(("mem","file")):
        peak=max(data[f"{c}.{path}.O3.compress.{n}"][t]["mib_s"]["p75"]
                 for c in SETS for n in WORKERS for t in TOOLS)
        for j,c in enumerate(SETS):
            ax=axes[i,j]
            grid(ax)
            title=("内存压缩" if path=="mem" else "文件归档")+"    /    "+CORPUS[c]
            ax.set_title(title,loc="left",pad=14,fontsize=14,weight="bold")
            for t,dx in zip(TOOLS,(-.028,.028)):
                seq=[data[f"{c}.{path}.O3.compress.{n}"][t]["mib_s"] for n in WORKERS]
                med=np.array([p["median"] for p in seq])
                err=[med-[p["p25"] for p in seq],[p["p75"] for p in seq]-med]
                ax.errorbar(xs+dx,med,yerr=err,marker=MARKERS[t],ms=7,color=COLORS[t],
                            lw=2.2,capsize=4,mew=1.25,markerfacecolor="white")
            ax.set_ylim(0,peak*1.14)
            ax.set_xlim(-.23,4.25)
            ax.set_xticks(xs,["S","T1","T4","T8","T16"])
            if not j:
                ax.set_ylabel("MiB/s",labelpad=6)
    fig.text(.045,.054,"S 表示压缩库不启动工作线程，绑在单核。T1 至 T16 各使用指定数量的工作线程，任务大小为 1 MiB。",color=GRAY,fontsize=11)
    fig.text(.045,.026,"文件路径保留默认异步读写。输入已预读，输出不强制同步写回。上下两行分别定标，横轴为离散档位。",color=GRAY,fontsize=11)
    save(fig,dest,"scaling")


def paired(dest):
    raw=[r for r in lines("runtime") if not r["warm"]]
    cases=(("compress",0,"单核压缩"),("compress",16,"T16 压缩"),("decompress",0,"固定流解压"))
    fig,axes=plt.subplots(1,2,figsize=(12,7.3),sharex=True)
    fig.subplots_adjust(left=.162,right=.958,bottom=.17,top=.75,wspace=.12)
    header(fig,"同轮配对的吞吐差异","-O3   /   逐轮计算 (毕昇吞吐 − GCC 吞吐) ÷ GCC 吞吐   /   单位为 %",legend=False)
    extent=0
    for j,c in enumerate(SETS):
        ax=axes[j]
        grid(ax,"x")
        ax.set_title(CORPUS[c],loc="left",pad=14,weight="bold",fontsize=15)
        ax.axvline(0,color=GRAY,lw=1.2)
        ax.axhline(2.5,color=GRID,lw=1.3)
        labels=[]
        for k,kind in enumerate(("mem","file")):
            for pos,(a,n,name) in enumerate(cases):
                y=k*3+pos
                labels.append(("内存" if k==0 else "文件")+" · "+name)
                group=[r for r in raw if (r["opt"],r["action"],r["path"],r["workers"],r["corpus"])==(3,a,kind,n,c)]
                pairs={(r["round"],r["tool"]):r["ns"] for r in group}
                values=[100*(pairs[i,"gcc"]/pairs[i,"bs"]-1) for i in range(len(group)//2)]
                extent=max(extent,max(abs(v) for v in values))
                lo,mid,hi=np.percentile(values,[25,50,75])
                ax.scatter(values,y+np.linspace(-.145,.145,len(values)),color=GRAY,alpha=.48,s=21,zorder=2,lw=0)
                color=COLORS["bs" if mid>0 else "gcc"]
                ax.plot([lo,hi],[y,y],lw=5.2,color=color,zorder=3)
                ax.scatter([mid],[y],s=70,marker="D",c=color,edgecolors="white",zorder=4)
        ax.set_yticks(range(6),labels if j==0 else [""]*6,fontsize=11)
        ax.set_ylim(5.5,-.5)
    bound=math.ceil(max(5,extent*1.07)/5)*5
    axes[0].set_xlim(-bound,bound)
    fig.text(.045,.047,"灰点为 11 轮实测，粗线为中间 50% 的配对差，菱形为中位数。零线左侧为 GCC 较快，右侧为毕昇较快。",fontsize=11,color=GRAY)
    save(fig,dest,"paired")


def trace_plot(dest):
    fig,axes=plt.subplots(2,1,figsize=(12,8.7),sharex=True)
    fig.subplots_adjust(left=.087,right=.97,bottom=.146,top=.764,hspace=.46)
    header(fig,"八任务构建的最后一段时间","-O3 诊断构建第 1 轮   /   每段代表一个 C 文件的编译过程，深色标出最后完成的文件",False)
    span=0
    for i,t in enumerate(TOOLS):
        item,=[r for r in traces() if r["round"]==0 and r["opt"]==3 and r["tool"]==t]
        ax=axes[i]
        grid(ax,"x")
        slots=[0]*8
        units=item["objects"]
        tail=max(units,key=lambda o:units[o]["end"])
        for obj,r in sorted(units.items(),key=lambda pair:pair[1]["start"]):
            j=slots.index(min(slots))
            assert slots[j]<=r["start"]
            slots[j]=r["end"]
            ax.barh(j,(r["end"]-r["start"])/1e9,left=r["start"]/1e9,height=.79,
                    color=COLORS[t] if obj==tail else ("#afc3d9" if not i else "#9ccdc3"),
                    edgecolor="white",lw=.45)
        end=max(slots)/1e9
        span=max(span,end)
        ax.axvline(end,color=COLORS[t],lw=1.1,ls="--")
        ax.set_yticks(range(8),[str(x+1) for x in range(8)],fontsize=9)
        ax.set_ylim(7.7,-.7)
        ax.set_ylabel("并发槽位",fontsize=11)
        ax.set_title(LABELS[t]+"     /     "+Path(tail).stem+f".c 最后完成，跨度 {end:.2f} 秒",
                     fontsize=13,color=COLORS[t],weight="bold",pad=10,loc="left")
    limit=5*math.ceil(1.02*span/5)
    axes[1].set_xticks(np.arange(0,limit+1,5))
    axes[1].set_xlim(0,limit)
    axes[1].set_xlabel("自首个编译任务开始的时间（秒）")
    fig.text(.045,.037,"槽位按起止时间重建，不对应物理核。图中不含归档与最终链接。诊断数据单列，未并入正式构建样本。",fontsize=11,color=GRAY)
    save(fig,dest,"timeline")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--build-only",action="store_true")
    args=parser.parse_args()
    configure()
    args.out.mkdir(exist_ok=True,parents=True)
    raw,_=artifacts("build")
    build(series(raw,"build"),raw,args.out)
    if not args.build_only:
        summary=report()
        scaling(summary["runtime"],args.out)
        paired(args.out)
        trace_plot(args.out)
    print("charts",args.out)
