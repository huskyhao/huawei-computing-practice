# Ascend310B1 上的动态 Batch 档位选择

[中文博客](blog.md) · [标题与标签](metadata.json) · [官方资料](sources.md) · [发布范围](PUBLICATION.md)

从同一个 ONNX 编译出 4 个静态 OM、一个四档动态 OM 和一个五档动态 OM。在同一块板上比较一次补齐、两次串行执行、按输入长度选择静态模型和增加中间档位。全部样本和权重由代码生成。

## 复核已保存的测量

从本目录运行。Python 3.10 至 3.13 标准库可复核清单、预实验、正式结果、元数据、随机次序及分段和。使用原始文件的字节校验，不要先改换行或重新生成图片。

```bash
python scripts/verify_artifacts.py
python scripts/analyze.py --check
python scripts/compare64.py --label formal64 --check
```

前一条已包含后两条的核验。后两条单独执行会显示每组统计。完整实验目录另有原始验证数组，安装 NumPy 后可运行 `python scripts/verify_outputs.py`。它从种子重建矩阵，以 int64 和 np.dot 对比板端预验证留下的所有有效输出，另可加 `--label pilot`。每次正式计时的输出在板上即时核对，CSV 只保留耗时与请求参数。

重新绘图需要 Matplotlib 和中文字体，例如 Microsoft YaHei 或 Noto Sans CJK SC。运行 `python scripts/plot.py` 会更新 [分位数图](assets/split.png) 和 [分段图](assets/stages.png)，建议在副本里操作。

## 在板端重新实验

实测环境为 AArch64、Ascend310B1、Ubuntu 22.04.3、CANN 8.0.0（ATC 和 pyACL）、Python 3.10.12、NumPy 1.24.0、ONNX 1.16.2。代码只在 ACL_DEVICE 模式下运行，依赖 Bash、taskset 和 npu-smi。默认绑 CPU 2，可按机器可用核心设置 CPU。不要启用 python -O。

在**新的空目录中只复制 scripts/ 子目录**，激活匹配 CANN 的 Python 环境。也可设置 EXPERIMENT_VENV 为该环境的根目录，或用 ASCEND_SETUP 指定工具链环境脚本。首次编译会创建 models/、logs/ 和 measurements/。

```bash
source scripts/env.sh
python scripts/build.py
bash scripts/measure.sh pilot 2 8 4
bash scripts/measure.sh formal 11 160 32
python scripts/add64.py
taskset -c 2 python scripts/compare64.py --label pilot64 --rounds 2 --repeats 8 --warmup 4
taskset -c 2 python scripts/compare64.py --label formal64
python scripts/compare64.py --label formal64 --check
```

各脚本按上述顺序运行。measure.sh 的四项参数是新标签、轮数、每轮重复数和每种组合的预热次数。模型或实验标签已存在时会拒绝覆盖。若沿用已编译的模型再测一轮，请换新标签，并把补测命令的 `--reference` 指向新的主实验标签。对照脚本默认读取 formal 中的校验摘要。复现实验自行生成的文件不使用原始清单。

## 文件和统计口径

| 文件 | 用途 |
| --- | --- |
| [build.py](scripts/build.py) 与 [add64.py](scripts/add64.py) | 生成含动态首维的 ONNX，检查四个档位，编译六个模型。命令、返回码、大小和哈希见 [主编译](measurements/build.json) 与 [补充编译](measurements/plus64.json) |
| [plan.py](scripts/plan.py) 与 [benchmark.py](scripts/benchmark.py) | 生成 21 种组合，核对描述符与字节，记录每个请求 |
| [主实验原始数据](measurements/formal/requests.csv) 与 [汇总](measurements/formal/summary.json) | 36,960 个请求、42,240 次执行，含 3 种拆批 |
| [compare64.py](scripts/compare64.py)、[补测原始数据](measurements/formal64/requests.csv) 与 [汇总](measurements/formal64/summary.json) | 6 种组合、10,560 次请求。五档 OM 强制选 128 和 64，对照四档 OM 的 128 档 |
| [主预实验](measurements/pilot) 与 [补测预实验](measurements/pilot64) | 分别 336、96 个请求，独立归档 |
| [主实验运行记录](measurements/formal/run.json) 与 [补测记录](measurements/formal64/run.json) | 记录种子、预热次数、模型或脚本哈希与正确性签名 |

CSV 的 rows 为有效行数，sent_rows 为实际送入模型的总行数，executions 为同步执行次数。policy 在主实验中分为 dynamic（四档向上取档）、static（选相应静态模型）、max128（固定静态 128）、split（四档串行两次）。已选静态 128 时不重复测 max128。补测的 four 和 five 区分两个动态 OM。

pack_ns、copy_ns、set_ns、execute_ns、read_ns 和 other_ns 加总为 total_ns，单位均为纳秒。静态路径无设档步骤。other_ns 含循环、分段计数及结果拼接等余项。各路径时钟读取次数随实际执行和设档次数变化。P95 在排序后取下标 0.95 × (样本数 − 1) 的线性插值。ratios 使用同轮请求均值之比的中位数。博客中的百分比单独用完整请求 P50 计算。完整统计保留全部样本。

板端管理状态为 Alarm，原因未查明。所有结论限定于文中说明的运行条件。

## 逐项复核博客数据

以下保留分位数、平均耗时和静态模型对照，方便对照原始 CSV。表中各组耗时的单位均为微秒。

### 补零与拆成两批

| 有效行数 | 补零方案 | 补零 P50 / P95（微秒） | 拆批方案 | 拆批 P50 / P95（微秒） |
| ---: | ---: | ---: | ---: | ---: |
| 17 | 32 | 153.50 / 172.36 | 16 + 1 | 259.68 / 287.03 |
| 33 | 128 | 236.33 / 258.71 | 32 + 1 | 276.04 / 302.50 |
| 64 | 128 | 239.94 / 262.09 | 32 + 32 | 305.97 / 334.19 |

### 33 行的平均耗时

| 33 行请求 | 切片和补零 | 输入拷贝 | 设档 | 同步执行 | 读回 | 拼接等 | 总计（微秒） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 补到 128 | 37.79 | 50.50 | 7.75 | 129.68 | 11.43 | 2.77 | 239.91 |
| 拆成 32 + 1 | 13.30 | 21.26 | 12.33 | 210.82 | 12.30 | 10.55 | 280.56 |

拆批在准备和拷贝上平均省了约 **53.72 微秒**，同步执行一项却多花了 **81.14 微秒**。再算上多设一次档、读回两次和拼接，整条路径平均多花 40.65 微秒。表中各项独立四舍五入，差额用原始数值计算。

### 对照静态模型

我还用同一份 ONNX 分别编译了 batch 为 1、16、32、128 的四份静态 OM，全部常驻。下面比较三种部署方式，耗时为主实验完整请求的 P50。

| 有效行数 | 只用静态 128 | 四档动态 OM 向上取档 | 多个静态 OM 向上取档 |
| ---: | ---: | ---: | ---: |
| 1 | 208.16 | 125.13 | 101.23 |
| 16 | 210.19 | 135.84 | 114.00 |
| 17 | 210.14 | 153.50 | 125.23 |
| 32 | 211.98 | 145.72 | 119.35 |
| 33 | 212.43 | 236.33 | 212.43 |
| 64 | 216.46 | 239.94 | 216.46 |
| 128 | 190.44 | 214.01 | 190.44 |

单位为微秒。最后三行的两种静态策略都调用静态 128，表里复用了同一组测量。

对 17 行请求，手头只有一份静态 128 时，换成动态 OM 能少拷贝 96 KiB 输入。如果可以常驻静态 32，直接调它又更快。动态路径的设档 P50 为 6.69 微秒，而两者同步执行的 P50 分别为 109.28 和 88.52 微秒。只看设档接口耗时，解释不了整个差距。这里没有逐算子跟踪，无法确定编译后哪一步造成了执行差异。

### 板端编译和设置 batch

这里用 ATC 的 `--dynamic_batch_size` 做离散档位。把 ONNX 首维写成动态，只完成了第一步。编译命令决定运行时有哪些档位可选。

```bash
atc --framework=5 --model=models/net.onnx --output=models/dynamic \
    --soc_version=Ascend310B1 --input_format=ND --input_shape=x:-1,256 \
    --dynamic_batch_size=1,16,32,128 --precision_mode=must_keep_origin_dtype
```

我用一个合成的小网络模拟逐目标处理。每一行有 256 个 float32 特征，先乘一个 256×512 的权重矩阵，做 ReLU，再乘一个 512×128 的矩阵。每行单独计算，补出来的行不会影响前面 33 行的结果。这里没有跑摄像头或检测器。

板端查询到的动态 OM 有两个输入。数据缓冲区容量为 131,072 字节，另有 4 字节的控制输入 `ascend_mbatch_shape_data`。程序按描述符返回的顺序和长度创建两个缓冲区，用 pyACL 设置档位。下面是一次补零请求的核心步骤，省略了资源创建和释放。

```python
# desc、mid、inputs、outputs 和各缓冲区已经准备好
profiles, ret = acl.mdl.get_dynamic_batch(desc)
check(ret, "get_dynamic_batch")
index, ret = acl.mdl.get_input_index_by_name(desc, "ascend_mbatch_shape_data")
check(ret, "get_input_index_by_name")

valid = 33
gear = min(g for g in profiles["batch"] if g >= valid)
payload = raw + bytes((gear - valid) * 256 * 4)
check(acl.rt.memcpy(src, capacity, acl.util.bytes_to_ptr(payload),
                    len(payload), 3), "D2D")
check(acl.mdl.set_dynamic_batch_size(mid, inputs, index, gear), "set_batch")
check(acl.mdl.execute(mid, inputs, outputs), "execute")
result = acl.util.ptr_to_bytes(dst, valid * 128 * 4)
```

这里的 `raw` 是连续排列的 33 行输入。最后一个设档参数填实际档位值，例如 128。控制输入的索引从名称查询，不能把 128 填到索引的位置。

还有三个容易混淆的数字。以加了 64 档的模型为例，输出区按最大档分配，能放 128 行。选 64 档后，预检时 `get_cur_output_dims` 返回 `[64, 128]`。应用只需要其中前 33 行，所以只读回 33 × 128 × 4 = 16,896 字节。

### 实验环境与校验

实验使用 Orange Pi AIpro、Ascend310B1、Ubuntu 22.04.3、CANN 8.0.0、Python 3.10.12、NumPy 1.24.0 和 ONNX 1.16.2。应用绑在 CPU 2，OpenMP 和 OpenBLAS 各一个线程，运行模式为 ACL_DEVICE。各次同步拷贝均在板端完成，不含主机往加速卡传输的时间。

- 固定种子生成 8 组输入和一套权重，数值都取自 −2 到 2 的整数，以 float32 送进模型。两层累加的绝对值上界分别是 1,024 和 1,048,576，可以用整数矩阵乘法给出精确参考。这样便能逐字节检查有效输出，包括拆批拼接后的行序。
- 每种组合先验证形状和数值，再预热 32 次。正式测 11 轮，每轮重复 160 次，每次重新打乱组合顺序。主实验 21 种组合，补测 6 种，共 **47,520 个请求、52,800 次同步执行**。每个请求都通过输出核对。预实验另存，未计入统计。
- P50 和 P95 基于每组全部 1,760 个请求，保留慢样本。分段包含 Python 和接口调用成本。计时排除了生成输入、选择执行方案、模型加载、形状检查、结果校验和写文件。设备管理工具在测量前后都显示 `Alarm`，原因未确定，且未独占设备。这些数字仅描述该板当时的表现。
