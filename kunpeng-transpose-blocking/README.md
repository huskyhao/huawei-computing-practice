# 共享负载下看缓存分块：鲲鹏矩阵转置的墙钟与CPU耗时

[博客正文](blog.md) · [完整结果表](measurements/table.md) · [来源](sources.md) · [公开范围](PUBLICATION.md)

三种方阵维度、两种朴素访问顺序和三种分块，9 轮共 135 条批次记录。保留墙钟和线程 CPU 耗时，明确共享背景负载，不当作独占机器标称性能。

## 普通电脑复核

    python scripts/analyze.py --check
    python scripts/verify_artifacts.py

仅需 Python 标准库。重新绘图运行 scripts/make_figure.py，需要 Matplotlib。metadata.json 保存博客分类标签，无日期字段。

measurements/raw.csv 是原始记录，run.json 保存配置和随机顺序；kernels.s 是正式构建汇编，source-sha256.txt 核对实测代码。UBSan 分别检查五个内核。270 次全页查询与完整结果正确性检查均通过。

## 实机重跑

需要识别 -mtune=tsv110 的 GCC 14、Python 3、numactl；CPU 4 与节点 0 可用，允许查询本进程页面位置。最大源与目标合计 128 MiB，使用一个线程，初始化与检查有少量附加内存。

保留旧结果，另复制 src/、scripts/ 到新的工作目录运行：

    CC=gcc PYTHON=python3 NUMACTL=numactl bash scripts/run.sh

NixOS 可用变量指定已有工具链。raw.csv 存在时停止。其他拓扑应同时修改源码和脚本的固定 CPU/节点约束。只控制本进程映射，不改系统 THP、频率或其他任务。

使用标量代码但并未关闭全部编译器展开；不同 tile 的结果是完整实现差异。CPU 时钟不排除缓存与内存竞争。首次调用因编译器路径笔误在编译前停止，未产生测量，说明保存在 logs/，不混入正式数据。本轮未推送 GitHub。
