# 昇腾 310B1 部署 YOLOX-Nano 与 Tiny 的端到端延迟和召回率实测

## 一、实验目的

在边缘设备上做图片巡检，应用拿到的是一段 JPEG 字节，交给业务的是一组带类别和分数的框。若只计时一次模型调用，图片解码、缩放、数据复制以及重复框抑制都被排除在外。它们会影响模型选型，尤其当两份模型在 NPU 上只相差几毫秒时。

这里把同一批图片交给 YOLOX-Nano 和 YOLOX-Tiny，验证三个问题。

1. 在同一块开发板上，从 CPU 的 ONNX Runtime 切换到 NPU 的 OM 后，调用延迟和整图延迟分别能降多少？
2. 将输入固定为 416 × 416，换成 Tiny 要增加多少整图时间，能多找回哪些目标？转换前后有多少框发生变化？
3. 检测头输出 3,549 个候选。先检查目标置信度，能否在保留检测结果的同时减少 CPU 后处理时间？

## 二、实验内容

### 2.1 实验平台与软件版本

| 项目 | 实测配置 |
| --- | --- |
| 开发板与芯片 | Orange Pi AIpro 20T，Ascend310B1，设备 0 |
| 系统与内核 | Ubuntu 22.04.3 LTS，Linux 5.10.0+，aarch64 |
| CPU 与内存 | 4 个逻辑 CPU，进程可用 0–2，系统内存 23.12 GiB |
| 昇腾工具链 | CANN 8.0.0，ATC、pyACL，npu-smi 23.0.0 |
| 运行环境 | Python 3.10.12，glibc 2.35，ONNX 1.16.2 |
| CPU 推理和图像处理 | ONNX Runtime 1.18.1，OpenCV 4.10.0.84，NumPy 1.24.0 |
| 检测模型 | 官方 YOLOX 0.1.1rc0，Nano 与 Tiny，ONNX opset 11 |

板端的进程亲和性允许使用三个逻辑 CPU，因此选 1 线程和 3 线程作为 CPU 基线。OpenCV 和外部数学库各限制为单线程。实验前后 `npu-smi` 都报告电流读数告警 `80E3A203`，本次只比较执行时间和检测结果，不据此估算功耗或能效。

### 2.2 模型介绍与实验方案

YOLOX 是单阶段无锚框检测器。这里使用官方发布的两份 ONNX，二者均识别 COCO 的 80 个类别。导出图中，Nano 和 Tiny 分别有约 90 万和 505 万个初始化张量元素。两者的输入和输出完全相同，可以共用一套图像处理与解码代码。

- 输入为 `1 × 3 × 416 × 416` 的连续 FP32 数据。取宽、高两个方向缩放系数的较小值，等比缩放，图像靠左上放置，右侧与底部补 114。保留 OpenCV 的 BGR 顺序和 0 到 255 的取值范围。
- 步长 8、16、32 分别产生 52 × 52、26 × 26、13 × 13 个网格，共 3,549 个位置。输出 `1 × 3549 × 85`，每行有 4 个框参数、1 个目标置信度和 80 个类别分数。
- 每行取目标置信度乘类别分数的最大值。保留过阈值的行，中心坐标由网格偏移和步长恢复，宽高取指数后乘步长，再除以缩放比例映射回原图。按类别执行非极大值抑制（NMS），连续坐标 IoU 阈值为 0.45，每图最多 100 个框。

每个模型有四条路径。CPU 运行原始 ONNX，分别开 1、3 个算子内线程。NPU 两条路径共用同一份 OM，只改变 CPU 对输出的处理顺序。除专门比较早筛的实验外，CPU 和 NPU 均使用早筛。

### 2.3 模型部署与实验步骤

#### 准备环境并生成 OM

将项目的 `scripts/`、`requirements.txt` 和 `samples/` 复制到新的实验目录，并在该目录中执行以下命令。先激活装有 CANN 编译依赖的 Python 环境，或将 `EXPERIMENT_VENV` 设为它的根目录。脚本会加载 CANN 环境变量，将 ONNX Runtime 和 OpenCV 等增量依赖安装到项目内的 `.deps`。

```bash
source scripts/env.sh
npu-smi info
grep Cpus_allowed_list /proc/self/status
bash scripts/install.sh
python scripts/fetch.py
python -u scripts/build.py
python scripts/environment.py
```

下载脚本逐文件核对 SHA-256。板上直接拉取模型时遇到网络超时，可以在能访问上游的机器下载，将两个 ONNX 按原名放入 `models/`，再运行 `python scripts/fetch.py --offline`。编译脚本先检查 ONNX 的合法性、输入名和静态形状，随后为两份模型各执行一次 ATC。以下是日志中 Nano 的实际命令，工作目录为 `logs/atc_nano/`，正常运行脚本后无需重复执行。

```bash
atc --framework=5 --model=../../models/nano.onnx \
    --input_format=NCHW --input_shape=images:1,3,416,416 \
    --soc_version=Ascend310B1 --output=../../models/nano
```

`--framework=5` 指定 ONNX，`images` 是图中的输入名。用静态形状固定两条路径的计算规模，原图的长宽变化由预处理吸收。两份图均直接通过转换，未手工替换算子，也未额外指定精度模式。OM 的输入输出描述为 FP32，仅据此无法推断每个内部算子的精度。

#### 核对设备和推理路径

`scripts/engine.py` 在启动时核对 OM 摘要，初始化 ACL 并建立设备 0 的上下文，检查 `acl.get_soc_name()` 和 `acl.rt.get_run_mode()`。实测分别为 `Ascend310B1` 和 0。模型加载后从描述符读出输入 2,076,672 字节、输出 1,206,660 字节。对应的 Dataset、DataBuffer 和内存在多张图间复用。

下面是 NPU 路径的关键操作。`check` 检查 ACL 返回码，`self.x` 和 `self.y` 保存已经分配的缓冲区和 Dataset。这里按集成式设备运行模式使用复制方向 3，迁移到有独立 Host 的设备时应重新选择复制方式。

```python
payload = x.tobytes()
check(
    acl.rt.memcpy(self.x.ptr, self.x.size, acl.util.bytes_to_ptr(payload), len(payload), 3),
    "device-to-device input",
)
before = tick()
check(acl.mdl.execute(self.model, self.x.ds, self.y.ds), "execute")
after = tick()
raw = acl.util.ptr_to_bytes(self.y.ptr, self.y.size)
```

CPU 对照显式指定 `CPUExecutionProvider`，校验会话的实际执行提供程序。NPU 直接同步执行已加载的 OM。两者都返回 NumPy 数组，后续使用同一个解码函数。测试图可以替换为自己的照片。

```bash
python scripts/detect.py --backend cpu --threads 1 --model nano samples/coffee.png samples/chelsea.png
python scripts/detect.py --backend npu --model tiny --out-dir predictions samples/coffee.png samples/chelsea.png
python scripts/probe.py measurements/ranges.json
python scripts/check.py measurements/check
```

#### 处理置信度边界

首次功能检查把目标置信度和类别分数严格限制在 [0, 1]，Nano 在咖啡图上的 CPU 输出触发了 `AssertionError`。分开检查两个分支，咖啡图最小目标置信度为 −5.9605 × 10⁻⁸，猫图上为 −1.1921 × 10⁻⁷。于是保留原始浮点值，将检查范围扩展到 [−10⁻⁶, 1 + 10⁻⁶]，另行拒绝非有限值。

早筛利用了类别分数的上界。若某行的目标置信度比最终阈值低得足够多，这一行的 80 个乘积都不会通过。实现中给预筛留出 2 × 10⁻⁶ 的余量，最终比较仍使用原阈值。这个前提适用于此处已经输出分数的检测头，若模型输出原始 logits，需先确认分数变换。

```python
p = y[0]
candidates = np.flatnonzero(p[:, 4] >= threshold - 2e-6) if gated else np.arange(len(p))
if not len(candidates):
    return []
values = p[candidates] if gated else p
scores = values[:, 4:5] * values[:, 5:]
categories = scores.argmax(axis=1)
prob = scores[np.arange(len(categories)), categories]
valid = prob >= threshold
```

#### 从小样本检查到正式测量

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

先检查两张已知物体的图，再用 16 张验证集图片跑通四组精度评测。计时也先用 4 张图预跑。`--write` 只用于新结果，复核现有记录时省去这个参数。若板端无法获取 COCO 文件，可以转移两个原始 ZIP，执行 `python scripts/fetch.py --coco --offline` 核对后直接从归档读取。

### 2.4 测试方法

**检测质量。** 使用 COCO val2017 全部 5,000 张图，包含 36,335 个非群体目标和 446 个群体标注。每个模型均比较 CPU 3 线程和 NPU。按同图同类、分数从高到低作一对一匹配，优先匹配普通标注。未命中普通标注又充分落入群体区域的框计为忽略，覆盖比例的分母取检测框面积。查准率为命中数除以命中数与误检数之和，召回率为命中数除以非群体目标总数，均先跨图和类别累计。

主工作点取分数 0.30、匹配 IoU 0.50，另检查分数 0.10、0.50 和更严格的 IoU 0.75。用 pycocotools 2.0.10 的 COCOeval 独立匹配，逐组核对计数。这里报告固定工作点指标，未计算 COCO mAP。早筛与全算则在分数 0.10 和 0.30 下，逐图比较完整检测列表，包括类别、分数和框坐标。

**延迟。** 用固定种子 31643 从验证集抽取 48 张图片，将 JPEG 字节预先读入内存。每种配置预热 10 次，随后 9 轮，每轮重排图片顺序，并在每张图内打乱八种配置的顺序。共 3,456 条正式请求，单图、串行、模型常驻。每条记录的六段时间相加必须等于整图时间。

**统计范围。** 从 JPEG 解码开始，依次记录缩放与排布、准备输入、同步调用、读取输出和后处理，到产生原图坐标的框列表为止。CPU 调用使用 `session.run`，NPU 调用只包围 `acl.mdl.execute`，复制与字节转换在相邻阶段。文件读取、模型加载、画框和写盘另计或排除。P50 取中位数，P95 取升序第 ⌈0.95 × 样本数⌉ 个值，串行吞吐按总张数除以总处理秒数计算。

### 2.5 实验结果

#### 模型转换与实际检测

| 模型 | Conv 节点 | 其中分组卷积 | ONNX（MiB） | OM（MiB） | 编译（秒） |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nano | 113 | 30 | 3.49 | 3.17 | 222.36 |
| Tiny | 83 | 0 | 19.28 | 10.48 | 231.13 |

编译耗时来自各一次板上转换。下图是两份 OM 在 scikit-image 的 Coffee 和 Chelsea 两张 CC0 样图上的输出。杯子和猫均检出。Tiny 还给出了分数 0.461 的勺子框，若将阈值升至 0.50，该框就会被过滤。两张图只用于观察输出，不参与下面的统计。

![两种 OM 在咖啡和猫样图上的原图坐标检测框与分数](assets/examples.png)

#### 固定阈值下的检测质量

分数均取 0.30。命中、误检、漏检和忽略四列按 IoU 0.50 统计，最后一列使用 IoU 0.75。

| 模型 | 路径 | 命中 | 误检 | 漏检 | 忽略 | 查准率@0.50 | 召回率@0.50 | 召回率@0.75 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano | CPU 3 线程 | 14279 | 5563 | 22056 | 774 | 71.96% | 39.30% | 28.53% |
| Nano | NPU | 14277 | 5547 | 22058 | 765 | 72.02% | 39.29% | 28.56% |
| Tiny | CPU 3 线程 | 17408 | 6097 | 18927 | 938 | 74.06% | 47.91% | 36.59% |
| Tiny | NPU | 17397 | 6091 | 18938 | 939 | 74.07% | 47.88% | 36.56% |

![两份 OM 的三个工作点及各目标面积组的召回率](assets/quality.png)

判定大小使用原始标注面积，小于 32² 像素为小目标，介于 32² 与 96² 之间且不含上界为中目标，其余为大目标。各组分别有 15,264、12,392、8,679 个目标。分组召回率使用全体匹配后的命中数，按真值面积归组。

#### 单图延迟与串行吞吐

每行有 432 次正式测量。就绪时间来自正式计时进程启动时的一次会话创建，NPU 还包括模型描述符和缓冲区准备。两份 OM 共用一次约 1.04 秒的 ACL 初始化，未计入表中。模型的加载顺序固定，因此不能用单次就绪值推断哪个模型的冷启动更快。

| 模型 | 路径 | 就绪 ms | 调用 P50 ms | 整图 P50 ms | 整图 P95 ms | 张/秒 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Nano | CPU 1 线程 | 83.6 | 133.61 | 143.47 | 155.46 | 6.91 |
| Nano | CPU 3 线程 | 77.5 | 72.82 | 82.55 | 117.11 | 11.52 |
| Nano | NPU | 312.8 | 2.47 | 13.47 | 16.99 | 73.84 |
| Tiny | CPU 1 线程 | 94.7 | 420.37 | 430.06 | 449.39 | 2.32 |
| Tiny | CPU 3 线程 | 81.0 | 166.05 | 176.54 | 254.29 | 5.28 |
| Tiny | NPU | 137.9 | 3.43 | 14.58 | 18.64 | 67.99 |

![CPU 与 NPU 的整图中位延迟，以及 NPU 路径各阶段的平均时间](assets/latency.png)

#### 同一份 OM 的两种后处理

下表的时间单位为毫秒。筛后候选数取整个验证集的平均数，指还要做 80 类评分的位置数。全算和早筛两列是后处理 P50。节省时间按同一张图片、同一轮配对相减后取中位数，因此可能与两列中位数之差略有不同。

| 模型 | 筛后候选/图 | 全算 P50 | 早筛 P50 | 后处理节省 | 整图节省 | 整图更快次数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano | 36.2 | 2.022 | 0.892 | 1.089 | 1.088 | 427/432 |
| Tiny | 42.5 | 2.126 | 1.052 | 1.071 | 1.081 | 423/432 |

### 2.6 结果分析

#### 模型调用快了多少，应用能得到多少

以同板 CPU 3 线程为基线，Nano 的调用 P50 比值为 29.52 倍，Tiny 为 48.47 倍。改用整图 P50 计算，比值降为 6.13 倍和 12.11 倍。以 Tiny 为例，平均 14.71 ms 中，解码 5.71 ms，缩放与排布 2.88 ms，准备输入和读取输出合计 1.50 ms，实际同步调用 3.51 ms，后处理 1.12 ms。这里各段用均值分解，四舍五入后会有尾差。

解码与预处理合计占 Nano 整图平均耗时的 63.2%，占 Tiny 的 58.4%。这解释了为何 Tiny 的 ONNX 文件约为 Nano 的 5.5 倍，NPU 整图 P50 却只增加约 1.11 ms。两条路径处理的像素数、输入输出字节数和候选总数相同。Nano 的图中还有 30 个分组卷积，单看模型字节数也无法推断每种卷积的实际耗时。若要继续降延迟，优先单独测试解码和缩放实现更有针对性。

#### 转换误差与选型依据

同一模型从 CPU 3 线程切到 OM，Nano 的命中总数减少 2 个，Tiny 减少 11 个，召回率分别降低约 0.006 和 0.030 个百分点。还需要核对每个框的位置。将 CPU 的输出框作为参照，在同类且 IoU 至少为 0.95 的条件下做一对一匹配，Nano 的 20,616 个 CPU 框中有 20,280 个匹配，Tiny 的 24,443 个中有 24,332 个匹配。两者在所有图片上的目标置信度平均绝对误差分别为 0.000146 和 0.0000416。接近阈值的框和相互覆盖的框仍可能因分数或排序变化而被不同地保留。

同用 NPU、分数 0.30 时，Tiny 比 Nano 净增 3,120 个命中，误检也多了 544 个。小、中、大目标的命中净增分别为 1,226、1,371、523 个。小目标召回率从 12.55% 提升到 20.58%，仍有近八成漏检。若应用主要寻找远处微小物体，应另测更高分辨率或分块方案。

人工复核资源有限时，还可以比较相近召回率的工作点。Tiny 将阈值提到 0.50，召回率为 39.51%，接近 Nano 在 0.30 下的 39.29%。此时 Tiny 的查准率为 85.29%，误检从对照组的 5,547 个降至 2,476 个，少 55.4%。这是验证集上的阈值比较，计时表仍对应 0.30，业务阈值需用独立样本校准。

#### 早筛减少了什么

分数阈值为 0.30 时，Nano 平均只需给 36.2 个位置算分类乘积，Tiny 为 42.5 个。省去大量乘法和最大值搜索后，两种模型的后处理在各自 432 对请求中都更快。实际整图仍有 5 对和 9 对未加速，其他阶段的波动可以抵消这约 1 ms 的收益。全量精度测试共检查 20,000 份输出，两档阈值下早筛与全算的最终框列表逐项一致。这里未改变 NPU 的执行图，也未减少输出数据的读取量。

正式测量时系统一分钟负载读数约为 18.63–19.65。负载值还计入不可中断等待任务，不能直接转换为 CPU 使用率。九轮 NPU 整图 P50 的范围为 Nano 13.36–13.64 ms、Tiny 14.38–14.81 ms。单板、单进程和 48 张抽样 JPEG 的结果适合比较这些路径，无法直接给出多路摄像头、网络传输或持续满载时的吞吐上限。

## 三、实验结论

1. 在这块 Ascend310B1 上，常驻 OM 把 Nano 和 Tiny 的整图 P50 从 3 线程 CPU 的 82.55、176.54 ms 降到 13.47、14.58 ms。需要区分同步执行与完整图片处理的时间。
2. 若预算允许多约 1.11 ms，优先试 Tiny。相同阈值下召回率从 39.29% 提升到 47.88%，提高约 8.59 个百分点。若更看重较小的 OM 文件或较低的整图延迟，Nano 仍有优势。
3. 对这两份已输出置信度的模型，可以先筛目标置信度，再做分类乘积。配对后整图中位节省约 1.08–1.09 ms。换模型时应重新核对分数范围、阈值和逐框一致性。

[GitHub 项目与完整复现脚本](https://github.com/huskyhao/huawei-computing-practice/tree/main/orangepi-ascend-yolox)
