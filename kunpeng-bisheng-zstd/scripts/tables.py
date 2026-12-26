"""Markdown tables used verbatim in the report and in the full numeric appendix."""
import argparse
from pathlib import Path

from config import TOOLS, SETS, WORKERS, LEVELS
from analysis import RESULTS, report
from records import lines,load

INPUT={"source":"源码","objects":"目标文件"}
LABEL={"gcc":"GCC","bs":"毕昇"}
ACTION={"compress":"压缩","decompress":"恢复"}
MODE={"mem":"内存","file":"文件","on":"异步开","off":"异步关","bulk":"一次输入","stream":"分段输入"}


def table(header,rows):
    def line(row):
        assert len(row)==len(header)
        return "| "+" | ".join(map(str,row))+" |"
    return "\n".join([line(header),line(["---"]*len(header)),*map(line,rows)])


def fmt(d,digits=2):
    return f"{d['median']:.{digits}f} [{d['p25']:.{digits}f}, {d['p75']:.{digits}f}]"


def pct(x):
    return f"{x:+.2f}%"


def paired(change):
    s=change["paired_percent"]
    return f"{s['median']:+.2f} [{s['p25']:+.2f}, {s['p75']:+.2f}]"


def med(c,t,k):
    return c[t][k]["median"]


def both(cell,field,digits=1):
    return " / ".join(f"{med(cell,t,field):.{digits}f}" for t in TOOLS)


def cell(d,c,path,action="compress",w=0,opt=3,key="runtime"):
    return d[key][f"{c}.{path}.O{opt}.{action}.{w}"]


def workers(n):
    return "S" if n==0 else "T"+str(n)


def sequence_table(d,details=False):
    rows=[]
    for label,cell in d["sequence"].items():
        c,path,n=label.split(".")
        first,second=[cell[key] for key in ("primary_first","repeat_first")]
        case=f"{INPUT[c]} · {MODE[path]} T{n}"
        if details:
            rows.append([case," / ".join(f"{cell['mib_s'][t]['median']:.2f}" for t in TOOLS),
                         *[pct(second[t]["median"]) for t in TOOLS],
                         "，".join(f"{v:+.2f}" for v in cell["groups"])])
        else:
            rows.append([case," / ".join(str(first[t]["n"]) for t in TOOLS),
                         *[pct(first[t]["median"]) for t in TOOLS],
                         paired(dict(paired_percent=cell["percent"])),f"{cell['positive']} / {len(cell['groups'])}"])
    if details:
        return table(["复测条件","吞吐 MiB/s，G / 毕","G 先跑","毕先跑","依轮序的四次一组吞吐差异 %"],rows)
    return table(["压缩条件","主测先跑次数 G / 毕","主测 G 先跑","主测毕先跑","复测差异 % [P25, P75]","毕昇较快组数"],rows)


def inputs(d):
    rows=[]
    checks=load("check_build")
    for key in SETS:
        info=d["corpus"][key]
        rows.append([INPUT[key],f"{info['files']:,}",f"{info['bytes']:,}",
                     f"{info['bytes']/2**20:.2f}",f"{checks['streams'][key]['bytes']:,}"])
    return table(["归档","文件数","tar 字节","tar MiB","固定解压流字节"],rows)


def builds(d):
    rows=[]
    for j in (1,8):
        for opt in LEVELS:
            c=d["build"][f"O{opt}.j{j}"]
            effect=c["change"]["seconds"]
            rows.append([f"-O{opt} -j{j}",*[fmt(c[t]["seconds"],3) for t in TOOLS],
                         pct(effect["percent"]),paired(effect),both(c,"rss_mib")])
    return table(["选项","GCC 秒","毕昇秒","耗时降幅","配对降幅 %","峰值 MiB，G / 毕"],rows)


def sizes(d):
    rows=[]
    for o in LEVELS:
        c=d["build"][f"O{o}.j8"]
        rows.append([f"-O{o}",both(c,"cli_bytes",0),both(c,"text_bytes",0),both(c,"archive_bytes",0)])
    return table(["优化","CLI 字节，G / 毕",".text 字节，G / 毕","静态库字节，G / 毕"],rows)


def single(d):
    rows=[]
    for corpus in SETS:
        for action in ACTION:
            for opt in LEVELS:
                c=cell(d,corpus,"mem",action,0,opt)
                effect=c["change"]["mib_s"]
                rows.append([INPUT[corpus],ACTION[action],f"-O{opt}",
                             *[f"{med(c,t,'mib_s'):.2f}" for t in TOOLS],
                             pct(effect["percent"]),paired(effect),f"{effect['positive']}/{effect['n']}"])
    return table(["输入","单核","优化","GCC","毕昇","吞吐提升","配对提升 %","毕昇较快"],rows)


def threaded(d):
    rows=[]
    for corpus in SETS:
        for opt in LEVELS:
            mem=cell(d,corpus,"mem",w=8,opt=opt)
            file=cell(d,corpus,"file",w=8,opt=opt)
            rows.append([INPUT[corpus],f"-O{opt}",both(mem,"mib_s"),pct(mem["change"]["mib_s"]["percent"]),
                         both(file,"mib_s"),pct(file["change"]["mib_s"]["percent"]),
                         paired(file["change"]["mib_s"])])
    return table(["T8 输入","优化","内存 G / 毕","内存提升","文件 G / 毕","文件提升","文件配对提升 %"],rows)


def cli(d):
    rows=[]
    for corpus in SETS:
        for n in (0,8,16,None):
            c=cell(d,corpus,"file","decompress" if n is None else "compress",n or 0)
            speed=" / ".join(f"{c[t]['speedup']:.2f}" for t in TOOLS)
            rows.append([INPUT[corpus],workers(n) if n is not None else "恢复",both(c,"ms"),
                         pct(c["change"]["ms"]["percent"]),both(c,"cpu_ms",0),both(c,"rss_mib"),
                         speed if n is not None else "—",paired(c["change"]["ms"])])
    return table(["输入","文件","墙钟 ms","耗时降幅","CPU ms","RSS MiB","相对 S 倍数","配对降幅 %"],rows)


def io_short(d):
    rows=[]
    for corpus in SETS:
        for action in ACTION:
            on=cell(d,corpus,"on",action,key="io")
            off=cell(d,corpus,"off",action,key="io")
            rows.append([INPUT[corpus],ACTION[action],both(on,"mib_s"),both(off,"mib_s"),
                         pct(off["change"]["mib_s"]["percent"]),paired(off["change"]["mib_s"])])
    return table(["单核文件","操作","异步开 G / 毕","异步关 G / 毕","关闭后毕昇相对 GCC","关闭后配对提升 %"],rows)


def counters(d,all_opts=False):
    rows=[]
    for c in SETS:
        for a in ACTION:
            for o in (LEVELS if all_opts else (3,)):
                group=cell(d,c,"pmu",a,opt=o,key="pmu")
                tail=both(group,"misses_per_kib",2) if "misses_per_kib" in group["gcc"] else "不可用"
                rows.append([INPUT[c],ACTION[a],f"-O{o}",both(group,"cycles_per_byte",3),
                             both(group,"instructions_per_byte",3),both(group,"ipc",3),tail])
    return table(["输入","单核","优化","周期/B","指令/B","IPC","分支失误/KiB"],rows)


def sizes_on_disk(d):
    rows=[]
    for c in SETS:
        for n in (0,1,4,8,16):
            memory=cell(d,c,"mem",w=n)
            file=cell(d,c,"file",w=n)
            rows.append([INPUT[c],workers(n),both(memory,"compressed",0),both(file,"compressed",0),both(file,"ratio",4)])
    return table(["输入","压缩","内存输出 B","文件输出 B","文件压缩比"],rows)


def profile(d):
    rows=[]
    for c in SETS:
        for a in ACTION:
            for t in TOOLS:
                h=d["hotspots"][".".join((c,a,t))]
                offset,n,op=h["top"]
                rows.append([INPUT[c],ACTION[a],LABEL[t],"`"+h["symbol"]+"`",h["size"],
                             f"{h['count']:,} / {h['total']:,}",f"{h['share_percent']:.1f}%",h["unmapped"],
                             f"`+0x{offset:x} {op}` ({n})"])
    return table(["输入","单核","构建","命中最多的符号","字节","样本/全部","占比","未映射","最常见偏移及次数"],rows)


def stack(d):
    from codegen import verify,OPS
    evidence=verify(load("codegen"))
    rows=[]
    for t in TOOLS:
        h=d["hotspots"]["source.decompress."+t]
        rec=evidence[t]
        counts=[len(rec["sp_offsets"][op]) for op in OPS]
        hit=rec["peak"]["source"]
        tip=f"+0x{hit['offset']:x} {hit['op']} {hit['operands']}"
        rows.append([LABEL[t],f"{h['size']:,}",f"{h['count']:,} / {h['total']:,}",*counts,"`"+tip+"`"])
    return table(["源码解压","符号字节","命中/样本",*OPS,"最常命中的偏移和指令"],rows)


def timing(d):
    rows=[]
    for o in LEVELS:
        for t in TOOLS:
            x=d["trace"][t+str(o)]
            longest=max(x["object_seconds"],key=x["object_seconds"].get)
            last="、".join(Path(p).stem for p in sorted(set(x["last"])))
            rows.append([LABEL[t],f"-O{o}",f"{x['span_s']['median']:.3f}",f"{x['occupied']['median']:.2f}",
                         f"{x['alone_s']['median']:.3f}",last,Path(longest).stem,f"{x['object_seconds'][longest]:.3f}"])
    return table(["编译器","优化","跨度 s","平均在编任务","单任务尾段 s","最后结束","中位数最大","该文件 s"],rows)


def scheduled(d):
    rows=[]
    for t in TOOLS:
        x=d["schedule"][t]
        rows.append([LABEL[t],f"{x['original_start']['median']:.3f}",f"{x['early_start']['median']:.3f}",
                    fmt(x["default"],3),fmt(x["early"],3),pct(x["change"]["percent"]),paired(x["change"])])
    return table(["编译器","原启动 s","提前后启动 s","原墙钟 s","提前后墙钟 s","降幅","配对降幅 %"],rows)


def mixed(d,short=False):
    rows=[]
    for c in SETS[:1] if short else SETS:
        for mode,label in (("bulk","一次压缩"),("stream","分段压缩"),("decode","固定帧解压")):
            action="decompress" if mode=="decode" else "compress"
            for base in TOOLS:
                g=cell(d,c,base+"_"+mode,action,key="mix")
                change=g["change"]["mib_s"]
                if short:
                    rows.append([label,LABEL[base],both(g,"mib_s",2),pct(change["percent"]),paired(change)])
                else:
                    rows.append([INPUT[c],label,LABEL[base],*[fmt(g[t]["mib_s"]) for t in TOOLS],
                                 pct(change["percent"]),paired(change),f"{change['positive']}/7"])
    if short:
        return table(["源码","其余 29 个文件","单文件 G / 毕","吞吐提升","配对提升 %"],rows)
    return table(["输入","操作","其余 29 个文件","单文件 GCC","单文件毕昇","吞吐提升","配对提升 %","毕昇较快"],rows)


def groups(d,key,paths,opts):
    rows=[]
    for c in SETS:
        for p in paths:
            for o in opts:
                for n in (*WORKERS,None):
                    a="decompress" if n is None else "compress"
                    group=d[key].get(f"{c}.{p}.O{o}.{a}.{n or 0}")
                    if group:
                        yield c,p,o,a,n,group


def full_speed(d,key="runtime",paths=("mem","file"),opts=LEVELS):
    rows=[]
    for c,p,o,a,n,g in groups(d,key,paths,opts):
        v=g["change"]["mib_s"]
        base=[INPUT[c],MODE[p],f"-O{o}","恢复" if n is None else workers(n)]
        rows.append([*base,*[fmt(g[t]["mib_s"]) for t in TOOLS],pct(v["percent"]),paired(v),
                     f"{v['positive']}/{v['n']}",both(g,"ms",2),pct(g["change"]["ms"]["percent"])])
    return table(["语料","路径","优化","模式","GCC MiB/s","毕昇 MiB/s","吞吐提升","配对提升 %","毕昇较快","毫秒 G / 毕","耗时降幅"],rows)


def resources(d,key="runtime",paths=("mem","file")):
    rows=[]
    for c,p,o,a,n,g in groups(d,key,paths,LEVELS):
        speed=" / ".join(f"{g[t]['speedup']:.2f}" for t in TOOLS) if n is not None and key=="runtime" else "—"
        peaks=" / ".join(f"{g[t]['threads']['minimum']}–{g[t]['threads']['maximum']}" for t in TOOLS)
        rows.append([INPUT[c],MODE[p],f"-O{o}","恢复" if n is None else workers(n),speed,
                     both(g,"cpu_ms"),both(g,"util_cores",2),both(g,"rss_mib"),peaks,
                     both(g,"inblock",0),both(g,"oublock",0)])
    return table(["输入","路径","优化","模式","相对 S","CPU ms","平均核数","RSS MiB","线程峰值范围","inblock","oublock"],rows)


def supplement(d):
    rows=[]
    for c in SETS:
        for a,n in [("compress",0),("compress",16),("decompress",0)]:
            for t in TOOLS:
                row=d["io_off_vs_on"][f"{c}.O3.{a}.{n}.{t}"]
                rows.append([INPUT[c],"恢复" if a=="decompress" else workers(n),LABEL[t],pct(row["percent"]),paired(row)])
    return table(["输入","文件","编译器","关闭异步读写后的吞吐变化","配对变化 %"],rows)


def api(d):
    rows=[]
    for r in sorted(lines("api_pilot"),key=lambda r:(r["corpus"],r["workers"],r["tool"],r["api"])):
        c,w,t,p=r["corpus"],r["workers"],r["tool"],r["api"]
        g=cell(d,c,p,w=w,key="api")
        rows.append([INPUT[c],workers(w),LABEL[t],MODE[p],r["compressed"],"相同" if r["matches_cli"] else "不同",
                     fmt(g[t]["mib_s"]),f"{med(g,t,'cpu_ms'):.2f}"])
    return table(["输入","模式","编译器","API","压缩字节","试跑与 CLI 帧","正式 MiB/s","CPU ms"],rows)


def buffers(d,detail=False):
    rows=[]
    for c in SETS:
        for path,mode in (("buffered","默认缓冲"),("stable","稳定输入")):
            speed=cell(d,c,path,key="window")
            trace=cell(d,c,path,key="dispatch")
            intro=[INPUT[c],mode]
            if detail:
                for t in TOOLS:
                    frame,=[r for r in lines("window_pilot") if (r["corpus"],r["path"],r["tool"])==(c,path,t)]
                    kind="、".join(MODE[m] for m in frame["matches"]) or "均不同"
                    rows.append([*intro,LABEL[t],fmt(speed[t]["mib_s"]),frame["compressed"],kind,
                                 int(med(trace,t,"plain_bytes")),int(med(trace,t,"ext_bytes")),
                                 f"{med(trace,t,'cycles_per_byte'):.3f}",f"{med(trace,t,'instructions_per_byte'):.3f}"])
            else:
                for k in ("calls","plain","ext"):
                    values={v for t in TOOLS for v in [trace[t][k]["minimum"],trace[t][k]["maximum"]]}
                    assert len(values)==1
                change=speed["change"]["mib_s"]
                rows.append([*intro,int(med(trace,"gcc","calls")),int(med(trace,"gcc","plain")),
                    int(med(trace,"gcc","ext")),both(speed,"mib_s",2),pct(change["percent"]),paired(change)])
    if detail:
        return table(["输入","缓冲","版本","MiB/s","输出 B","帧匹配","普通路径 B","extDict B","周期/B","指令/B"],rows)
    return table(["单核输入","策略","流调用","普通路径","extDict","MiB/s，G / 毕","吞吐提升","配对提升 %"],rows)


def build_appendix(data):
    doc=["# Zstandard 全部对照表",
         "G / 毕 表示 GCC 在前，毕昇在后。方括号为第 25 和第 75 百分位，方括号前是中位数。所有内存和文件速率按未压缩字节计算。S 为零压缩工作线程，T1 至 T16 是工作线程数。恢复均用同一份单流。",
         "组间变化用两组中位数计算。耗时降幅为 (GCC − 毕昇) / GCC，吞吐提升为 (毕昇 − GCC) / GCC。配对列先按相同轮次计算百分比，再取中位数和四分位数。正负号不表示显著性。",
         "## 语料与构建",inputs(data),builds(data),sizes(data),
         "以下是单独的 3 轮 -j8 诊断。跨度从第一个编译进程启动到最后一个退出，平均在编任务为 41 个任务时长之和除以跨度。尾段仅统计最后一个任务独占的那段时间。文件名省略 .c。",timing(data),
         "另做 5 轮 -O3 -j8，唯一改动为把 lib/compress/zstd_lazy.o 列为第一个构建目标。启动指该文件相对首个编译任务的启动偏移。降幅以同一编译器原顺序的墙钟为分母。",scheduled(data),
         "## 主对照的 11 轮配对测量",full_speed(data),
         "平均核数按 CPU 时间除以同一边界的墙钟时间。峰值 RSS 覆盖整个进程，内存路径含输入、输出、恢复校验及预热。线程数为每进程轮询峰值的最小值至最大值。inblock 和 oublock 是内核资源计数，不能直接当作介质上的物理字节数。",resources(data),
         "## -O3 的输出大小与压缩比","压缩比为 tar 字节数除以压缩文件字节数。",sizes_on_disk(data),
         "## 运行先后次序复查",
         "均为 -O3 压缩。主测列按先跑的程序拆分原有 11 对，再取各子组的配对吞吐差异中位数。复测每组按 G、毕、毕、G 或相反次序运行，计算两次毕昇吞吐的几何均值相对两次 GCC 吞吐几何均值的变化。复测列报告 8 组的中位数与四分位数。",sequence_table(data),
         "下表仅含独立复测。吞吐为各 16 次的中位数。按每组相邻的前两次、后两次各成一对，按谁先跑拆为两组，每组 8 对。正值均表示毕昇吞吐较高。",sequence_table(data,True),
         "## 独立的异步 I/O 对照","每个条件另做 7 轮。第一、二表均按相同开关对比编译器。第三表固定编译器，分母是开启异步时的吞吐。",full_speed(data,"io",("on","off")),resources(data,"io",("on","off")),supplement(data),
         "## 在内存中复现命令行的分段调用","试跑保存帧摘要并用另一编译器的程序解码。每档再做 7 轮，独立于主计时。",api(data),full_speed(data,"api",("bulk","stream"),(3,)),
         "## 只改变流式输入缓冲策略",
         "同一输入指针，逐次增大可见范围。前表列出每帧流接口调用数和两种双快速匹配入口的调用数。吞吐来自 7 轮无插桩程序，块计数来自单独的 3 轮链接包装测试。两种编译器得到相同的调用数。",buffers(data),
         "帧匹配指与上一节哪种试跑的 SHA-256 相同。按匹配器入口累加字节数，其他路径未计入。这里的硬件计数含包装开销，只用于这组对照。",buffers(data,True),
         "## 单核硬件计数和独立热点采样","周期和指令均按原文大小归一化。分支失误为通用事件的计数，未换算预测率。IPC 为每周期指令数。每项 7 轮，计数器单独运行。",counters(data,True),
         "另用未插入计数器的原始内存程序，每个场景采样至少 10 秒。分母含未映射到可执行文件符号的样本。符号边界可能因内联、克隆和常量传播而不同。偏移相对符号起点。",profile(data),
         "下表限于两版序列解码热点，四个助记符列只统计以 sp 为基址的静态出现次数。最常命中的指令取自整个符号。",stack(data),
         "## 只替换一个目标文件",
         "固定静态库其余 29 个成员，只改变一个成员的编译器。压缩替换 zstd_double_fast.o，解压替换 zstd_decompress_block.o。每项 7 轮，MiB/s。对照分母为同一库底下该文件来自 GCC 的吞吐。此处的混合产物仅用于定位。",mixed(data)]
    return "\n\n".join(doc)+"\n"


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result=build_appendix(report())
    if args.out:
        with args.out.open("x",encoding="utf8",newline="\n") as f:
            f.write(result)
    else:
        assert result==(RESULTS/"tables.md").read_text("utf8")
    print("PASS",len(result),"characters")
