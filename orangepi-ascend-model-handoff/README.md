# 昇腾 310B1 双模型串联推理实验

[实验报告](blog.md)比较 Python 中转、板内直接拷贝、共享中间缓冲区和合并模型。固定每批 64 条样本，中间特征 256 KiB。完整请求 P50 依次为 361.61、308.89、176.38、117.38 μs。设备非独占，测量前后 `npu-smi` 均报告 `Alarm`。这些数字只描述该环境中的观察结果。

## 数据与脚本

| 路径 | 用途 |
| --- | --- |
| [metadata.json](metadata.json)、[sources.md](sources.md)、[PUBLICATION.md](PUBLICATION.md) | 分类标签、核查资料和公开范围 |
| [scripts/plan.py](scripts/plan.py) | 模型维度、随机种子和分组顺序 |
| [scripts/build.py](scripts/build.py)、[measurements/build.json](measurements/build.json) | 生成 ONNX，校验参考结果，记录 ATC 命令、模型摘要和编译结果 |
| [scripts/benchmark.py](scripts/benchmark.py)、[scripts/run.sh](scripts/run.sh) | 加载并检查 OM，预检、预热、计时和校验 |
| [预实验](measurements/pilot/)、[正式实验](measurements/formal/)、[仅计请求起止时间的对照](measurements/control/) | 每组含逐请求计时 `requests.csv`、运行参数及校验记录 `run.json`、统计结果 `summary.json` |
| [平均耗时分解](assets/stages.png)、[各轮中位数](assets/rounds.png) | 由 [plot.py](scripts/plot.py) 从两组 CSV 绘制 |
| [manifest-sha256.txt](manifest-sha256.txt) | 可公开材料的逐文件 SHA-256 |

## 在普通电脑上复核

从项目目录运行，建议使用 Python 3.10 或更新版本。前两条命令只依赖标准库。第三条需要 NumPy。

```bash
python -B scripts/verify_artifacts.py
python -B scripts/analyze.py --check
python -B scripts/verify_outputs.py
```

- 前两项检查文件摘要、模型接口、请求顺序、计时分段、计数、统计值及正文表格。每个正式组有 11 × 300 × 4 条请求，预实验 2 × 12 × 4 条。各组均不含预热和计时前的正确性测试。
- 第三项由种子重新生成输入和权重，使用 int64 独立计算，再与运行记录中的 3 组中间值和 4 组最终值的 SHA-256 比较。若有本地验证存档，自动比对全部数组。加 `--require-npz` 可强制要求存档存在。
- 需要重绘时安装 Matplotlib 和中文字体（如 Noto Sans CJK SC），在工作副本中运行 `python -B scripts/plot.py`。字体和渲染版本可能改变图片摘要，原版摘要仅对应随附文件。

CSV 中每组的 `round`、`repeat`、`slot`、`input` 从 0 开始。六段时间和总时间均以纳秒记录，按输入、前段执行、中间传递、后段执行、合并执行、读回划分。未执行阶段为 0，仅测总时间的对照中分段留空。输出单位为微秒。百分位数按排序后位置 `(n−1) × p` 线性插值，降幅使用未舍入的 P50 计算。每轮四种方案先在同一批输入上交错执行，按方案分组计算各自的中位数。

## 在开发板上复现

在 Orange Pi AIpro / Ascend310B1 上准备 Bash、taskset、npu-smi、CANN 8.0.0 的 pyACL 和 ATC。实测环境为 Ubuntu 22.04.3 LTS、Python 3.10.12、NumPy 1.24.0、ONNX 1.16.2。先核对设备健康、CPU 亲和性和空间。不要用 Python 的优化模式运行测量脚本，以保留断言。

将 `scripts/` 单独复制到新目录，在该目录运行以下命令。若 CANN 环境脚本未安装于默认位置，先设置 `ASCEND_SETUP` 为对应文件路径。可选的 `EXPERIMENT_VENV` 指向已有 Python 虚拟环境。CPU 2 不可用时可设置 `CPU_ID` 并记录变更。

```bash
source scripts/env.sh
python -B scripts/build.py
bash scripts/run.sh pilot --rounds 2 --repeats 12 --warmup 4
bash scripts/run.sh formal
bash scripts/run.sh control --outer-only
python -B scripts/analyze.py
python -B scripts/analyze.py --check
python -B scripts/verify_outputs.py --require-npz
```

模型文件存入 `models/`，运行日志写入 `logs/`。重新编译请另选目录。复用模型测量时可换新标签，例如运行 `bash scripts/run.sh repeat1`，然后用 `python -B scripts/analyze.py --labels repeat1` 生成新统计，再用 `python -B scripts/verify_outputs.py --labels repeat1 --require-npz` 验证。已保存的结果不会被覆盖。
