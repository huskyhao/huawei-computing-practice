# 鲲鹏匿名内存需求分页与可写预填充

[博客](blog.md) · [完整表格](measurements/table.md) · [来源](sources.md) · [公开范围](PUBLICATION.md)

8/128 MiB 新匿名映射，按需访问、MADV_POPULATE_WRITE、每页写零三种策略；9 轮每配置 3 次，共 162 条正式记录。保存五阶段双时钟、缺页、上下文切换与目标 VMA 精确 RSS。最终完整内容与全页 NUMA 查询通过。

## 普通电脑复核

    python scripts/analyze.py --check
    python scripts/verify_artifacts.py

Python 标准库即可。重新生成 assets/demand-paging.png 用 scripts/make_figure.py，需要 Matplotlib。metadata.json 保存标题、分类和标签。

measurements/formal/raw.csv、run.json 是正式原始记录；summary.json 与 table.md 可重算；pilot 单独保存。kernels.s 与 compiler-flags.txt 保存实际构建；UBSan 的三种映射策略输出及 kernel-check.txt 保留独立内核验证。完整身份、环境、命令与二进制哈希留在本地 logs/ 和原设备。

## 实机重跑

需要 AArch64 Linux、支持 MADV_POPULATE_WRITE 的内核、支持 tsv110 的 GCC 14、Python 3、numactl。固定 CPU 4、内存节点 0、4 KiB 页面，允许查询自身页面。只影响自身映射，不修改全局 THP 或系统参数。

新目录复制 src/ 和 scripts/ 后执行：

    CC=gcc PYTHON=python3 NUMACTL=numactl bash scripts/run.sh --label rerun --rounds 9 --repeats 3
    python scripts/analyze.py --label rerun

已有 label 会停止，结果写入新的测量子目录。run.sh 的 UBSan 检查覆盖三种 8 MiB 映射；还可单独运行 scripts/check_kernels.sh，用 UBSan 检查零读、两个写种子、逐页触及及不整页尾部。该脚本遇到既有 kernel-check.txt 时停止。

每进程正式映射之前在独立 64 KiB 映射预热，最大工作映射 128 MiB，另有少量查询数组及守护边界。正式映射不预热数据页，以保持需求分页问题。

阶段和不等于完整生命周期，RSS 扫描与验证计时外执行但仍会影响状态；这些限制已在正文披露。
