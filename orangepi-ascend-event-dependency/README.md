# 双 Stream 依赖链与 Event 回收实测

[博客](blog.md) · [原始统计表](measurements/table.md) · [官方来源](sources.md) · [公开范围](PUBLICATION.md)

Orange Pi AIpro / Ascend310B1、CANN 8.0.0、Python 3.10.12、ACL_DEVICE。两种大小、三种依赖协议、九轮随机交错，2160 个正式窗口，4320 次链内复制。每窗口中间和最终结果完整字节核对通过。预实验独立保存于 measurements/pilot/。

## 普通电脑复核

    python scripts/analyze.py --check
    python scripts/verify_artifacts.py

只需 Python 标准库。重新生成配图执行 scripts/make_figure.py，需要 Matplotlib。metadata.json 含标题、分类、标签。

measurements/formal/windows.csv 保留逐窗口五个区间，run.json 保留随机顺序、计数和实测源码哈希；summary.json 与 table.md 可独立重算。logs/ 保存身份、设备、环境与完整运行输出。

## 实机重跑

使用与设备相匹配的 CANN 和 pyACL，三个 4 MiB 设备缓冲区，不加载模型、不安装全局依赖。新 label 不覆盖原始结果：

    EXPERIMENT_VENV=/path/to/venv taskset -c 2 bash scripts/run.sh --label rerun --rounds 9 --windows 40

run.sh 默认尝试沿用已有同系列实验虚拟环境，也可通过变量指定自己的环境。固定 CPU 2 与 ACL_DEVICE 模式须与目标机器匹配。

Event 在消费者完成后复位，并等待复位完成，随后才复用。chain_us 和 reusable_us 应分别解释；没有测试多 Event 流水线。管理工具 Alarm 持续存在，正文已披露，未执行设备管理修复。

新测量运行完成后，使用 python scripts/analyze.py --label rerun 分析新 label，汇总保存在对应测量子目录。默认 --check 核对的是已交付 formal 快照。
