# Orange Pi AIpro 上的 YOLOX-Nano 和 YOLOX-Tiny

[技术博客](blog.md) · [分类与标签](metadata.json) · [模型与数据出处](sources.md) · [双模型检测示例](assets/examples.png) · [延迟分解](assets/latency.png) · [召回率](assets/quality.png)

同一块 Ascend310B1 开发板，两份 416 × 416 ONNX。CPU 使用 ONNX Runtime 的 CPUExecutionProvider，NPU 使用 ATC 转换的 OM 和同步 pyACL。项目可以给单张或多张照片生成带框 PNG，也可以完整复现 COCO 验证集上的固定阈值比较。没有摄像头、视频解码或网络服务依赖。

## 先检查随附实测结果

普通电脑上的 Python 3.10 及以上即可。保留文件原始字节，在本目录执行。请勿启用 `-O`，核验使用了断言。

```bash
python -B scripts/verify.py
python -B scripts/quality.py
python -B scripts/stats.py
```

第一条同时核对文件摘要、转换记录、分类标签、文章表格、正确性和逐条计时。另外两条分别从标注与检测框重算命中情况、从原始请求重算中位数和分位数。离线检查无需 CANN、模型或原图。

可选的独立匹配检查需要 NumPy 和 pycocotools 2.0.10。重绘另需 Matplotlib 3.10.6、Pillow 11.3.0 和中文字体。用自己的分析环境安装绘图依赖，避免改动板端 CANN 配套包。默认字体为微软雅黑，也可用 `CJK_FONT` 指定中文字体文件。

```bash
python -B scripts/coco_check.py
python -B scripts/plot.py --out redrawn
```

[样图脚本](scripts/samples.py)可从 scikit-image 0.25.2 重建随附的两个 CC0 PNG。它核对上游原文件和解码像素，只保留必要 PNG 块。直接使用 [samples](samples/) 即可。

## 在集成式开发板部署

新建一个工作目录，复制本项目的 `scripts/`、`requirements.txt` 和 `samples/` 到里面，再进入该目录。这样可保留已发布的原始记录。以下命令使用 Bash，工作目录不变。每次测量写入一个未使用过的目录。

### 1. 准备环境

实测 Ubuntu AArch64、Python 3.10.12、CANN 8.0.0、npu-smi 23.0.0。需要可用的设备 0、ATC 及已安装 pyACL 和编译依赖的 Python 环境。用已激活的 CANN 虚拟环境，或先将 `EXPERIMENT_VENV` 设为其根目录。`ASCEND_SETUP` 可覆盖默认的 `/usr/local/Ascend/ascend-toolkit/set_env.sh`。实测编译环境已经含 NumPy 1.24.0、ONNX 1.16.2、protobuf 3.20.3、sympy 1.12、mpmath 1.4.1、packaging 24.2。新增依赖使用项目内的 `.deps`，不升级这些基础包。

```bash
source scripts/env.sh
npu-smi info
grep Cpus_allowed_list /proc/self/status
bash scripts/install.sh
python scripts/fetch.py
python -u scripts/build.py
python scripts/environment.py
```

[获取程序](scripts/fetch.py)通过 curl 下载官方 ONNX 并核对 SHA-256。网络受限时，可在另一台机器执行获取程序，按原名带回 `models/nano.onnx` 与 `models/tiny.onnx`，再执行 `python scripts/fetch.py --offline`。编译脚本会再次验证来源，并检查输入输出、算子和 ONNX 格式。两个 ATC 工作目录位于 `logs/atc_nano/` 和 `logs/atc_tiny/`，可分别查看日志和融合报告。OM 会随工具链变化，应与各自的 `measurements/build_*.json` 一起保留。

### 2. 实际检测

```bash
python scripts/detect.py --backend cpu --threads 1 --model nano samples/coffee.png samples/chelsea.png
python scripts/detect.py --backend npu --model tiny --out-dir predictions samples/coffee.png samples/chelsea.png
python scripts/probe.py measurements/ranges.json
python scripts/check.py measurements/check
```

图像参数可替换为自己的 JPG 或 PNG。输出为每张图片一行 JSON，`xyxy` 为原图的左上和右下连续坐标。可调 `--score`，默认 0.30。`--out-dir` 指定一个新目录，画框与保存不参加延迟统计。多图共用一次模型加载。仅运行 CPU 时，[推理入口](scripts/detect.py)不会初始化 ACL。

[原始分数诊断](measurements/ranges.json)记录两份模型在 CPU 与 NPU 上的分数范围。[功能检查](measurements/check/report.json)同时确认猫和杯子类别、输出形状、有限值、早筛与全算等价以及按类别抑制重复框。完整私有记录还保存这些样图的输出张量。

### 3. 正确性、精度与延迟

```bash
python scripts/fetch.py --coco
python -u scripts/evaluate.py measurements/pilot --pilot
python scripts/quality.py measurements/pilot --write
python -u scripts/evaluate.py measurements/quality
python scripts/quality.py measurements/quality --write
python -u scripts/bench.py measurements/timing_pilot --pilot
python scripts/stats.py measurements/timing_pilot --write
python -u scripts/bench.py measurements/formal
python scripts/stats.py --write
```

- 图像和标注两份源压缩包共约 1.07 GB，脚本从 ZIP 内按名称读取。离线传输后用 `python scripts/fetch.py --coco --offline` 核对。样图和 COCO 预跑都通过后再扩大规模。
- [完整评测](measurements/quality/)含 5,000 张图的标注数值、四份 CSV 框表与两份模型的 10,000 对张量误差摘要。框表按 0.10 保留，部署阈值为 0.30。每张图还在 0.10 和 0.30 逐框核对两种后处理。匹配时优先处理非群体真值，群体区域按与检测框交集除以检测框面积判定忽略。
- [正式计时](measurements/formal/requests.csv)记录选定的 48 张 JPEG、两份模型、四种运行路径，每组 10 次预热、9 轮正式处理。每条都有阶段纳秒数、输出摘要和运行顺序。`npu_dense` 对全部候选计算分类分数，`npu` 先筛目标置信度。这两种模式共用已加载的 OM 和同一推理缓冲区。
- `--write` 只用于刚完成的测量。使用 [COCO 官方实现复查](scripts/coco_check.py)自己生成的结果时，在独立分析环境执行 `python scripts/coco_check.py --write`。报告只比较指定工作点的微平均查准率、召回率及计数，未计算 COCO mAP。

[公开清单](manifest-sha256.txt)不含设备私有日志、模型、权重、编译缓存、COCO 照片和虚拟环境。本文不估算功耗，设备的电流读取在实测中存在告警。
