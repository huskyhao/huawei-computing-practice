# 精度模式名不是数值保证：昇腾ATC编译策略与推理误差实测

[博客正文](blog.md) · [结果表](measurements/table.md) · [来源](sources.md) · [公开范围](PUBLICATION.md)

同一 ONNX、权重与测试输入，独立编译三个精度模式，均成功。9 轮共 32,400 次正式请求，每次与对应模型输出基线逐位比较。保存 360 样本的 CPU 参考、各模式输出和数值误差。

## 普通电脑复核

    python scripts/analyze.py --check
    python scripts/verify_artifacts.py

标准库即可核对正式计时、编译状态、源图/代码身份与汇总。重新绘图用 scripts/make_figure.py，需要 Matplotlib。完整本地目录还保留模型和验证输出，可使用 NumPy 从 validation_outputs.npz 重算误差。

measurements/compile.json 为编译证据，formal/requests.csv 与 run.json 为正式记录；pilot 单独保存。models/ 与完整 logs/ 不导出公开稿。metadata.json 保存分类标签，无日期字段。

## 复现编译与推理

需要 Ascend310B1、CANN 8.0.0、可用 ATC/pyACL，以及 Python 3.10、NumPy 1.24、ONNX 1.16。现有项目的模型不被覆盖。

在新目录复制 scripts/ 并创建 models/、measurements/、logs/，准备系列固定的 digits_b32.onnx、test_data.npz、weights.npz：

    BASELINE_DIR=/path/to/baseline bash scripts/prepare_inputs.sh
    EXPERIMENT_VENV=/path/to/working/venv bash scripts/compile.sh
    EXPERIMENT_VENV=/path/to/working/venv taskset -c 2 bash scripts/run.sh --label rerun --rounds 9 --repeats 1200

编译器最多两个工作核；各模式有超时和独立诊断。已有编译记录、模型输出或 label 目录时停止，避免覆盖。若重新训练，应使用同一组 ONNX 权重和测试数据一起导出，不保证新环境与交付哈希或结果一致。

本地稿保留编译原始日志。设备 Alarm 及后台条件已在正文披露。本轮没有推送 GitHub。
