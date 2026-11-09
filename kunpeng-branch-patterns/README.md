# 鲲鹏分支模式与无分支求和

[博客](blog.md) · [完整表格](measurements/table.md) · [官方来源](sources.md) · [公开范围](PUBLICATION.md)

相同 uint32 多重集合、50% 选择比例、两种规模、四种排列与两个标量内核。九轮共 144 条正式批次，288 次全页位置查询，精确求和与八项独立小规模 UBSan 检查通过。16 条预实验单列。

## 已保存结果复核

    python scripts/analyze.py --check
    python scripts/verify_artifacts.py

只需 Python 标准库。重新生成配图执行 scripts/make_figure.py，需要 Matplotlib。metadata.json 保存标题、分类与标签。

src/bench.c 管理初始化、正确性、校准、双时钟与绑核/页检查；src/kernels.c 是两个单独编译单元内核。measurements/kernels.s 和 compiler-flags.txt 保留正式构建证据。formal/raw.csv、run.json 保存原始结果、顺序与源码哈希。

## 实机重跑

需要 AArch64 Linux、支持 -mtune=tsv110 的 GCC 14、Python 3、numactl。CPU 4、节点 0、4 KiB 页面和页面查询权限是本项目固定条件。其他拓扑须修改对应约束并重新验证。

在新目录复制 src/ 和 scripts/ 后运行：

    CC=gcc PYTHON=python3 NUMACTL=numactl bash scripts/run.sh --label rerun --rounds 9 --target .12

NixOS 可通过变量指定已有工具链；不安装系统包。原始 label 存在则停止。一个线程，输入最大 2 MiB；只修改自身映射的 THP 策略。

有条件内核实际包含 tbz；掩码源码被优化为 umaddl，保留循环分支。关闭 if-conversion 和向量化的结果不代表默认 O3 性能。未测 PMU，不能反推预测器结构或误预测率。完整环境及运行输出保留在 logs/。

新测量运行完成后，使用 python scripts/analyze.py --label rerun 分析新 label，汇总保存在对应测量子目录。默认 --check 核对的是已交付 formal 快照。
