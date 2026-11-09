# 单线程也能并行等内存：鲲鹏独立指针链与内存级并行实测

[技术博客](blog.md) · [结果表](measurements/table.md) · [来源](sources.md) · [公开范围](PUBLICATION.md)

一个线程、两个工作集、五种独立随机链数量，9 轮共 90 条批次计时、180 次全页位置检查。128 MiB 上随机读取吞吐由单链到 16 链提升约 3.63 倍。

## 复核交付

    python scripts/analyze.py --check
    python scripts/verify_artifacts.py

使用 Python 标准库，无需鲲鹏硬件。分析会核对源码身份、CPU/节点、页面数、读取总量和统计。去掉 --check 可重算结果；绘图脚本 scripts/make_figure.py 需要 Matplotlib。

measurements/raw.csv 为原始数值，run.json 记录随机顺序；kernels.s 是正式 O3 汇编，source-sha256.txt 标识实测源码。UBSan 使用独立小规模构建，输出与错误流均保留。metadata.json 保存标题、分类和标签。

## 在 AArch64 Linux 重跑

需要识别 -mtune=tsv110 的 GCC 14、Python 3、numactl，CPU 4 和节点 0 可用，并允许查询本进程页面位置。一个计时线程，最大工作集 128 MiB，另有初始化排列及少量检查内存。

将 src/、scripts/ 复制到新目录保留交付结果后执行：

    CC=gcc PYTHON=python3 NUMACTL=numactl bash scripts/run.sh

NixOS 可通过这三个变量指定已有工具链的可执行文件。raw.csv 已存在时停止，重跑另建目录。CPU 与内存节点在 C 程序和脚本都有约束；其他拓扑需要同步修改并重新验证。

页面查询只读本进程位置；MADV_NOHUGEPAGE 只影响本进程映射，不改系统 THP、NUMA balancing 或频率。完整环境日志在本地 logs/，公开稿只保留相对源码身份和数值证据。本轮没有推送两个新实验到 GitHub。
