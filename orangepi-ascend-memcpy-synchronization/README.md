# 提交完成不等于复制完成：昇腾pyACL同步与异步内存拷贝实测

[博客正文](blog.md) · [完整结果表](measurements/table.md) · [来源](sources.md) · [公开范围](PUBLICATION.md)

三条设备内复制路径、四种大小、1296 个完成窗口与 20,736 次调用。每个窗口在完成后逐字节核对目标数据。应用运行于香橙派的 Ascend310B1，ACL_DEVICE=0。

## 复核保存的结果

    python scripts/analyze.py --check
    python scripts/verify_artifacts.py

仅使用 Python 标准库，不要求 CANN。去掉 --check 可重算 summary.json 与 table.md。Matplotlib 绘图脚本为 scripts/make_figure.py。

measurements/formal/windows.csv 是原始窗口计时，run.json 记录配置、随机顺序、验证计数和实测代码哈希。循环阶段字段 submit_phase_us 在同步和逐次等待路径中包含等待，只在分组异步路径中是最终等待前的提交阶段。

metadata.json 保存分类和标签。完整机器日志在 logs/，不导出到公开稿。未复用已有模型计时，本实验不运行模型。

## 板端重跑

需要已安装 CANN 8.0.0 和 pyACL 的环境，不自动修改系统。两块设备缓冲区各为 8 MiB，地址要求 64 字节对齐。

    EXPERIMENT_VENV=/path/to/working/venv taskset -c 2 bash scripts/run.sh --label rerun --rounds 9 --windows 12

label 对应目录已存在时停止；新结果不覆盖 formal，latest-run.log 会更新。源准备、目标填充与读回验证在计时外，测量是热缓冲区完成成本，不能作为 PCIe、冷数据或物理 DRAM 带宽。

pilot 的 12 个窗口先验证全部大小与路径，正式记录单独保存。设备管理工具报告 Alarm，接口及字节验证通过，环境限制已在正文披露。本轮只整理本地完整稿和本地脱敏稿，未推送 GitHub。
