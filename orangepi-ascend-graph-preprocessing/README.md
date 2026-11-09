# 昇腾图内预处理与 CPU 归一化

[博客](blog.md) · [完整表格](measurements/table.md) · [来源](sources.md) · [公开范围](PUBLICATION.md)

同一权重与原始 uint8 输入，比较 CPU 每请求归一化、ONNX Cast/Mul 预处理和预打包 float32 基线。两个模型独立编译成功；24300 条完成请求逐次验证，三条路径的 360 样本输出逐位一致。

## 已保存快照复核

    python scripts/analyze.py --check
    python scripts/verify_artifacts.py

只需 Python 标准库。完整本地材料另支持 python scripts/verify_outputs.py，依赖 NumPy 和 measurements/formal/validation_outputs.npz；该数组不导出公开稿。重新绘图用 scripts/make_figure.py，依赖 Matplotlib。

models/ 保留完整 ONNX、OM、权重与测试数据；logs/ 保留身份、环境、编译和运行原始输出。measurements/prepare.json、compile.json、formal/requests.csv 与 run.json 保存模型变换、独立编译与计时溯源，pilot 单独保存。metadata.json 保存分类标签。

## 实机重跑

需要 Ascend310B1、CANN 8.0.0、ATC/pyACL、Python 3.10、NumPy 1.24、ONNX 1.16。使用已有隔离环境，不安装全局软件。

新建目录并复制 scripts/，创建 models/、measurements/、logs/；基线来自同系列 digits 模型导出的三份一致文件：

    python scripts/prepare.py --baseline /path/to/baseline/models
    EXPERIMENT_VENV=/path/to/venv bash scripts/compile.sh
    EXPERIMENT_VENV=/path/to/venv taskset -c 2 bash scripts/run.sh --label rerun --rounds 9 --repeats 900
    python scripts/analyze.py --label rerun

prepare/compile 记录和模型已存在时停止，新 label 独立保存。普通 Python 入口须先配置匹配 CANN 环境；compile.sh 与 run.sh 会加载工具链环境，EXPERIMENT_VENV 可覆盖默认同系列环境路径。

公开稿不附模型、权重及数据；可以按系列基础实验训练导出同名文件，重新做权重、图、数值与精度检查。更换数据或环境不得沿用交付哈希与结论。

prepacked_f32 的预处理在计时外，不作为原始数组端到端起点。ACL_DEVICE、管理 Alarm、未采集融合与算子 trace 等限制在正文中明确说明。
