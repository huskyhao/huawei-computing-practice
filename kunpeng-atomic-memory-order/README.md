# 内存序更强一定更慢吗：鲲鹏LSE原子加与GCC汇编实测

[博客正文](blog.md) · [结果表](measurements/table.md) · [来源](sources.md) · [公开范围](PUBLICATION.md)

三个编译期内存序、1/2/4 个工作线程、固定共享计数器和 LSE，9 轮共 81 条记录，162 次页面位置检查。全部计数、绑定、lock-free 与小规模 UBSan 检查通过。

## 保存结果复核

    python scripts/analyze.py --check
    python scripts/verify_artifacts.py

使用 Python 标准库，无需鲲鹏。分析核对操作数、最终计数、页面节点、源码哈希和汇编 RMW 指令。绘图脚本 scripts/make_figure.py 需要 Matplotlib。metadata.json 保存分类与标签。

raw.csv 为原始数值，run.json 保存配置和随机顺序；kernels.s 为正式构建汇编，source-sha256.txt 标识实测代码。CPU 时间、启动偏差与调度记录保留，不删除慢样本。

## 实机重跑

需要支持 LSE 的 AArch64 Linux、GCC 14、Python 3、numactl，CPU 4–7、12 和节点 0 可用，允许查询自身页面位置。工作线程最多 4 个，控制线程 1 个，计数器单独占 4 KiB 页。

保留原始 CSV，复制 src/、scripts/ 到新目录后运行：

    CC=gcc PYTHON=python3 NUMACTL=numactl bash scripts/run.sh

NixOS 可以变量指定已有工具链。raw.csv 存在时停止；其他拓扑需同步修改固定 CPU/节点约束。没有使用非原子数据竞争版本，也不把最终计数通过当作 payload 同步正确性的证明。

吞吐采用所有线程工作窗口，线程管理在窗口外；不要把聚合 ns/op 当成单条原子指令延迟。本轮只整理本地完整稿与脱敏稿，没有推送 GitHub。
