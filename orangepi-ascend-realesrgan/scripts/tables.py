"""Build the deployment timing row, headline results and numeric appendix directly from observations."""
import argparse
from pathlib import Path

from analysis import report,RESULTS,CASES
from records import STAGES, BACKENDS, load
from plan import PADS

LABEL={"board":"板卡图","photos":"自然图"}
SIZE={"board":"320 × 240","photos":"256 × 192"}


def table(columns,rows):
    def row(cells):
        assert len(cells)==len(columns)
        return "| "+" | ".join(map(str,cells))+" |"
    return "\n".join([row(columns),row(["---"]*len(columns)),*map(row,rows)])


def timing(d,case,backend,pad):
    return d["timing"][f"{case}.{backend}.{pad}"]


def quality(d,case,backend,key):
    return d["quality"][f"{case}.{backend}.{key}"]


def deploy(d):
    rows=[]
    for b in ("npu","cpu"):
        c=timing(d,"board",b,16)
        rows.append(["NPU · pyACL" if b=="npu" else "CPU · ORT 两线程","320 × 240","1280 × 960",
                     c["tiles"],f"{c['ms']['median']/1000:.3f} 秒",f"{c['ms']['p95']/1000:.3f} 秒"])
    return table(["同板路径","输入","输出","分块数","整图 P50","整图 P95"],rows)


def speed(d):
    rows=[]
    for scenario in CASES:
        for p in PADS:
            c=timing(d,scenario,"cpu",p)
            n=timing(d,scenario,"npu",p)
            rate=d["speedup"][f"{scenario}.{p}"]
            rows.append([LABEL[scenario],p,f"{n['factor']:.3f}",
                         *[f"{r['ms']['median']:.1f} / {r['ms']['p95']:.1f}" for r in (c,n)],
                         f"{c['fps']:.3f} / {n['fps']:.3f}",f"{rate['ratio_of_medians']:.2f}"])
    return table(["输入","pad","面积倍数","CPU P50 / P95 ms","NPU P50 / P95 ms",
                  "图/秒 CPU / NPU","P50 倍数"],rows)


def seam(d):
    rows=[]
    for scenario in CASES:
        for p in PADS:
            a,b=[quality(d,scenario,back,p) for back in BACKENDS]
            rows.append([LABEL[scenario],p,*[f"{r[where+'_mae']:.5f}" for r in (a,b) for where in ("seam","other")],
                         f"{b['outside_mae']:.5f}",f"{b['cross_mae']:.5f}"])
    return table(["输入","pad","CPU 接缝","CPU 内部其余","NPU 接缝","NPU 内部其余","NPU 外沿","NPU 对 CPU 全图"],rows)


def score(d,short=False):
    rows=[]
    for scenario in CASES:
        for b in (("bicubic","npu") if short else ("bicubic","cpu","npu")):
            for key in (["full"] if b=="bicubic" else ["full",16] if short else ["full",*PADS]):
                v=quality(d,scenario,b,key)
                title="双三次" if b=="bicubic" else b.upper()+(" 整图" if key=="full" else f" pad {key}")
                rows.append([LABEL[scenario],title,f"{v['psnr_db']:.3f}",f"{v['ssim']:.5f}",
                            "—" if b=="bicubic" else f"{v['psnr_better']} / {v['n']}",
                            "—" if b=="bicubic" else f"{v['ssim_better']} / {v['n']}"])
    return table(["输入","方法","PSNR dB","SSIM","PSNR 更高","SSIM 更高"],rows)


def timing_detail(d):
    rows=[]
    for case in CASES:
        for b in BACKENDS:
            for p in PADS:
                cell=timing(d,case,b,p)
                rows.append([LABEL[case],b.upper(),p,cell["n"],*[f"{cell['stage_ms'][k]['median']:.3f}" for k in STAGES],
                             f"{cell['ms']['median']:.3f}"])
    return table(["输入","后端","pad","样本","解码","切块","拷入","执行","拷出","拼接","编码","其他","全程"],rows)


def usage(d):
    rows=[]
    for b in BACKENDS:
        for p in PADS:
            r=d["resource"][f"{b}.{p}"]
            rows.append([b.upper(),p, *[f"{r[k]['median']:.2f}" for k in ("init_ms","load_ms","ready_ms")],
                f"{r['process_peak_mib']['median']:.1f} / {r['process_peak_mib']['max']:.1f}",
                *[f"{timing(d,c,b,p)['cpu_ms']['median']:.1f}" for c in CASES]])
    return table(["后端","pad","ACL 初始化 ms","加载 ms","总准备 ms","RSS 中位 / 最大 MiB",
                  "板卡图 CPU ms","自然图 CPU ms"],rows)


def pairs(d):
    rows=[]
    for case in CASES:
        for p in PADS:
            r=d["speedup"][f"{case}.{p}"]
            a=r["paired"]
            n=timing(d,case,"npu",p)
            c=timing(d,case,"cpu",p)
            rows.append([LABEL[case],p,n["tiles"],n["input_pixels"],
                f"{a['median']:.2f} [{a['p25']:.2f}, {a['p75']:.2f}]",f"{r['npu_faster']} / {n['n']}",
                f"{c['out_mpix_s']:.3f} / {n['out_mpix_s']:.3f}"])
    return table(["输入","pad","块数","实际输入像素","配对倍数 [P25, P75]","NPU 较快","输出 MPix/s，CPU / NPU"],rows)


def cross(d):
    rows=[]
    for case in CASES:
        for p in ("full",*PADS):
            k=quality(d,case,"npu",p)
            rows.append([LABEL[case],"整图" if p=="full" else p,f"{k['cross_mae']:.5f}",k["cross_max"],
                *[k[s+"_max"] if p!="full" else "—" for s in ("seam","other","outside")]])
    return table(["输入","pad","跨后端 MAE","跨后端最大差","NPU 接缝最大差","NPU 内部其余最大差","NPU 外沿最大差"],rows)


def atc(d):
    rows=[]
    for tag,ns in d["atc_seconds"].items():
        rec=load(tag+".json")
        h,w=rec["height"],rec["width"]
        rows.append([f"{w} × {h}",f"{4*w} × {4*h}",(w-128)//2 if h==w else "整图",
                     f"{ns:.2f}",rec["om_bytes"],rec["atc_rc"]])
    return table(["静态输入宽 × 高","静态输出宽 × 高","pad","ATC 秒","OM 字节","返回值"],rows)


def appendix(d):
    f=d["counts"]["formal"]
    blocks=[ "# Real-ESRGAN 实机数据附录",
        "本附录由 [tables.py](../scripts/tables.py) 从[逐组计时](../measurements/formal/)和[图像误差](../measurements/quality.jsonl)生成。详细方案与复核命令见[项目说明](../README.md)。",
        "## ATC 与端到端计时",atc(d),
        f"共 {f['blocks']} 个独立进程，剔除 {f['warmed']} 次组内预热，保留 {f['samples']:,} 次整图请求。下表每档每个后端分别有 24 次板卡图、192 次自然图。面积倍数计入边缘补齐和上下文，分母为输入宽乘高。吞吐为请求数除以实测总时长。P50 倍数为同组 CPU 中位数除以 NPU 中位数。",
        speed(d),
        "每一对图片在同一轮、同一 pad 和同一输入序号上取 CPU 时间与 NPU 时间之比，这里两边都用整图墙钟时间。输出吞吐只计最终保留的图像像素。",pairs(d),
        "## 各阶段与资源用量",
        "各列为独立的整图中位数，单位毫秒。各阶段的中位数不可直接相加。原始记录中同一请求的阶段和等于整图用时。CPU 路径无显式设备拷贝。",timing_detail(d),
        "初始化、加载和准备时间取每个后端每档 8 次启动的中位数。CPU 准备等于创建 ORT 会话，NPU 准备还包括 ACL、上下文、描述和缓冲区。RSS 是整个进程高水位，含两类输入、预热与 Python 运行时。末两列均为处理整图的进程 CPU 时间。",usage(d),
        f"组间共记录 {f['blocks']+1} 次状态，温度范围 {f['temp_c']['min']}–{f['temp_c']['max']} ℃，最低可用内存 {f['min_available_kib']/2**20:.2f} GiB，日志分区最低剩余 {f['min_log_free']/2**20:.2f} MiB。电流读取异常，不统计功耗。",
        "## 拼接与后端误差",
        "除最后一列外，各列比较同一后端的分块输出和整图输出。最后一列保持分块参数相同，比较 NPU 与 CPU 的整图像素。单位为每个 8 位通道的绝对差。",seam(d),
        "以下列出跨后端差异与 NPU 分块相对自身整图的最大通道差。",cross(d),
        "## 与已知参考图比较",
        "整图 RGB 的 PSNR 和 SSIM 先按图片计算，再等权平均。最后两列统计在同一图片上严格高于双三次插值的次数。",score(d)]
    return "\n\n".join(blocks)+"\n"


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    text=appendix(report())
    if args.out:
        with args.out.open("x",encoding="utf8",newline="\n") as f:
            f.write(text)
    else:
        assert text==(RESULTS/"tables.md").read_text("utf8")
    print("PASS",len(text),"characters")
