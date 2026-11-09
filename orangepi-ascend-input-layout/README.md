# NumPy切片不能直接当连续输入：昇腾pyACL输入布局与拷贝实测

[技术博客](blog.md) · [结果表](measurements/table.md) · [来源](sources.md) · [公开范围](PUBLICATION.md)

四条正确路径、43,200 条正式计时和一个错误的非连续指针负对照。所有正确路径在 360 样本上均为 352 个正确，logits 逐位一致；每个计时输出也逐次核对。

## 复核交付

    python scripts/analyze.py --check
    python scripts/verify_artifacts.py

分析仅使用 Python 标准库。去掉 --check 会重算汇总和表格；绘图需要 Matplotlib，运行 scripts/make_figure.py。

正式记录在 measurements/formal/，包含 requests.csv 和 run.json；summary.json、table.md 为衍生结果。原始逐样本输出保存在完整本地材料的 validation_outputs.npz。metadata.json 保存分类和标签，无日期字段。

## 开发板重跑

需要 Ascend310B1、CANN 8.0.0、可用 pyACL、Python 3.10/NumPy 1.24；脚本只支持实测 ACL_DEVICE=0，不自动安装全局软件。

模型和测试数据沿用系列资源复用实验的 models/digits_b32.om 与 models/test_data.npz；哈希记录于 formal/run.json，完整本地目录也保留文件。公开稿不带二进制，应先按合集已有 ONNX→OM 项目准备同架构 batch=32 模型和测试数据，或使用原固定材料；重建不保证相同哈希与浮点结果。

    BASELINE_DIR=/path/to/ascend310b-resource-reuse bash scripts/prepare_inputs.sh
    EXPERIMENT_VENV=/path/to/working/venv taskset -c 2 bash scripts/run.sh --label rerun --rounds 9 --repeats 1200

准备脚本遇到已有模型停止；每个 label 要求新测量目录，rerun 不覆盖 formal。日志 latest-run.log 会更新，保留旧日志时先复制。

初次 pilot 因 CPU 浮点参考容差设置不适合既有 OM 而停止；失败日志和旧代码快照保存在本地。修正为与任务相符的 CPU 类别一致性，同时保留跨路径逐位一致性；pilot-validated 及正式运行通过。失败记录未混入正式 CSV。

设备管理工具报告 Alarm，前后完整环境保存在 logs/。本实验不改变驱动或告警，结果不作为设备标称性能。本轮仅交付本地完整材料和公开稿，没有推送两个新实验到 GitHub。
