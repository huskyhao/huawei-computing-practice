# 昇腾 310B1 部署Real-ESRGAN 实战

[按步骤部署](blog.md) · [全部实验表](results/tables.md) · [可机读的统计结果](results/summary.json) · [模型文件说明](models/README.md) · [来源与许可](sources.md) · [SHA-256 清单](manifest-sha256.txt)

用香橙派 AIpro 的 Ascend310B1 把一幅 320 × 240 的板卡示意图放大成 1280 × 960 PNG。下面各列取自同一坐标，顺序为双三次插值、真实 NPU 输出和保留的高清参考图。

![插值、模型与参考图在接口、芯片小字和细线处的区别](assets/details.png)

[输入小图](assets/input.png) · [双三次插值](assets/bicubic.png) · [NPU 四倍图](assets/npu_16_board.png) · [同板 CPU 四倍图](assets/cpu_16_board.png) · [高清参考](assets/reference.png)

示意图用来测试图像处理，不能作为硬件接线资料。需要准确传达型号、针脚或小字时，应使用原始图稿或另外排字。

## 如何选择参数

建议从 **128 × 128 有效块、每边上下文 16 像素** 开始。模型每块接收 160 × 160，返回 640 × 640。裁去四边各 64 个输出像素，保留中心不超过 512 × 512 的部分。板卡图共 6 块，自然图每张 4 块。

板卡图的整图 P50 在同板 CPU 两线程上是 11.055 秒，在 NPU 上是 0.471 秒。前者是后者的 23.46 倍。按轮次和输入位置逐一配对，NPU 在 24 / 24 对里用时更短。

NPU 不加上下文时，接缝带相对一次整图推理的通道 MAE 为 6.0972。pad 16 时降至 0.2584，pad 32 时为 0.00032。这两档的整图 P50 分别为 471.2 和 516.9 ms。

这里的选择同时考虑接缝差异、额外计算和本机端到端耗时。对连续线条特别敏感，可试 `--pad 32`。此时每块计算像素数为 `192² / 160² = 1.44` 倍。只看接缝时越接近整图越好，整图基准本身也可能产生失真。

## 离线核对已发布数据

在本目录执行。前三条只依赖 Python 3.11 及以上的标准库，不需要设备、推理包、原始权重或网络。请启用 Python 断言。

```powershell
python -X utf8 -B scripts/verify.py
python -X utf8 -B scripts/analysis.py
python -X utf8 -B scripts/tables.py
```

校验器检查文件清单、6 条 ATC 命令和返回码、设备与权重身份、颜色和尺寸、每个请求的阶段求和、摘要重复性、分组顺序、配对、误差区域的样本数，以及正文和附录中的表格。公开目录含全部逐请求数值，包含预热，另有 275 条质量记录和部分原尺寸 PNG。未附权重、OM、编译缓存、全部中间 PNG 或原始日志。

在绘图电脑另建分析环境。这里使用 Windows x64 和 Python 3.13.5。完整性校验不会比较由其他字体渲染出的新图。

```powershell
python -m venv .analysis
$ap = ".\.analysis\Scripts\python.exe"
& $ap -m pip install -r requirements-analysis.txt
& $ap -X utf8 -B scripts/images.py --check
& $ap -X utf8 -B scripts/analysis.py --out ..\sr-analysis
& $ap -X utf8 -B scripts/tables.py --out ..\sr-analysis\tables.md
& $ap -X utf8 -B scripts/plot.py --out ..\sr-analysis\figures
& $ap -X utf8 -B scripts/images.py --out ..\sr-analysis\figures
```

`images.py --check` 读取 10 张 CPU/NPU 板卡结果、插值与蝴蝶样例，直接核对像素误差、SSIM、内部接缝和跨后端差异。其余自然图可从每张图的平方误差和、像素通道数、SSIM 与分区绝对误差和重新汇总。如需从原始像素重新计算所有指标，请按后文步骤复跑。重绘默认使用微软雅黑或 Noto Sans CJK，可显式设置 `CJK_FONT` 和 `CJK_BOLD` 字体文件。

## 部署和图片工具

只放大一张图时，跟随[教程](blog.md)即可，最小部署只需一个 160 × 160 OM。权重及固定提交中的网络定义由 [fetch.py](scripts/fetch.py) 校验后下载。降噪强度固定为 1，不混合弱降噪权重。[export.py](scripts/export.py) 读取 `SRVGGNetCompact`，移除框架注册装饰器，以严格匹配模式加载参数。原网络的 34 个卷积、33 个 PReLU、DepthToSpace、Resize 和 Add 全部保留。没有替换模型内部算子。

| 阶段 | 环境与边界 |
| --- | --- |
| 导出 | Windows、PyTorch 2.7.1 CPU、ONNX 1.18.0、opset 13，动态高宽，ONNX Runtime 1.22.1 交叉检查 |
| ATC | 香橙派 AIpro，Ubuntu 22.04.3 LTS，Python 3.10.12，CANN 8.0.0，静态 NCHW，输入 `rgb` |
| NPU | pyACL 运行模式 `ACL_DEVICE`，设备 0，输入输出均为 float32，单进程内复用上下文、模型和缓冲区，逐块同步执行 |
| CPU | 同板 ONNX Runtime 1.18.1，仅 CPUExecutionProvider，intra-op 2、inter-op 1，顺序执行，禁用 intra-op 自旋 |
| 图像 | NumPy 1.24.0、Pillow 11.3.0。板端 CPU 负责解码、切块、归一化、裁边拼接和 PNG 编码 |

初次 ATC 出现 `E40021`，编译子进程报告空字符串转换失败。保留失败记录。之后每个形状在独立的工作、缓存和临时目录里编译，`TE_PARALLEL_COMPILER` 和 `MAX_COMPILE_CORE_NUMBER` 设为 1。六次转换均成功，无法从共同改变的设置中区分唯一原因。

复测时另遇到 `EC0009`，对应的 Python 回溯为 `OSError: AF_UNIX path too long`。脚本为多进程套接字预留路径长度。若原临时目录名过长，就在项目根目录内按形状创建较短的专用目录，例如 `.t160x160`。如有失败，先保留日志，再在新的短路径下复试。

主实验复用板上已有的独立 CANN Python 环境，只在项目内增加推理和图片依赖。教程复测在干净目录用 `--without-pip` 建独立环境，用系统 pip 装入 `.deps`。原环境的 psutil 5.9.8 没有匹配该目标的预编译包，新清单选用 6.1.1。两份板端清单锁定 CPython 3.10、Linux AArch64 所需的 32 个 wheel 及 SHA-256，均不包含 CANN 本体。板上应已有驱动、工具包、算子包和 pyACL。默认读取 `/usr/local/Ascend/ascend-toolkit/set_env.sh`，可用 `ASCEND_SETUP` 指向对应的初始化脚本。

在已准备好的板端目录执行。所有目标文件名都应是新的。

```bash
source .board/bin/activate
source scripts/env.sh
python -B scripts/upscale.py assets/input.png output/board.png --pad 16
python -B scripts/upscale.py assets/input.png output/cpu.png --pad 16 --backend cpu --threads 2
```

CLI 接受 Pillow 能读取的静态图片，先处理 EXIF 方向，再转为 8 位 RGB。以 128 为步长，末块不足部分及超出图像的上下文均复制边缘像素。透明通道另走双三次插值，颜色通道由模型放大。输出宽和高各为转正后输入的 4 倍。输出必须为 PNG。模型输入峰值受分块大小控制，但程序仍需容纳整幅输入、输出和编码缓冲区。极大图片请先核对内存，动画、多帧和高位深保真不在测试范围内。

### 正确性

- [电脑导出检查](measurements/export.json) 将 160 × 160、53 × 91、192 × 256 三组高宽送入原模型和 ONNX，核对每个输出形状与浮点误差，随机种子 731。
- [实机探针](measurements/check/check.json) 对同一 RGB 输入保存原模型、板端 CPU 和 OM 输出。CPU 与 PyTorch 的浮点 MAE 为 4.34 × 10⁻⁷。8 位化后，NPU 对 CPU 的通道 MAE 为 0.27168，最大差为 3。连续两次执行相同 NPU 输入，最大浮点差为 0。红、绿、蓝三处最大通道均正确。
- 试过 1 × 1 灰度、83 × 61 RGBA、128 × 128、149 × 83 和 97 × 251 等输入，均核对实际输出尺寸。另在[独立复测](measurements/replay/)中核对可变透明度、带透明索引的调色板、EXIF 旋转 JPEG，以及教程命令生成的板卡图。
- 初测使用 3 个输入、4 档分块和整图推理，核对 15 对 CPU/NPU 输出后再做全量。质量组共 250 个模型输出。正式计时阶段不保存每次的重复图片，逐张保存字节数和 SHA-256，检查相同后端、输入和形状在各轮次的输出。

## 三类误差分别查看

### 拼接误差

分块输出与**同一后端**一次整图输出对照。固定有效块左上角，在输入的横纵方向每隔 128 像素产生一条内部分界线。输出的每条分界位于 512 的正整数倍处。以 0 为像素起始坐标，对每条分界 k 取 `[k−16, k+16)`，横纵交叉位置仅计一次。预先排除外沿 144 个输出像素，即 36 个输入像素，再将剩余区域分成接缝带与其他内部区域。外沿单列，避免把外部补边差异算进拼接误差。

下表单位为每个 8 位 RGB 通道的绝对差，先累加各图对应区域的误差和，再除以总通道数。最后一列切换为后端之间的对照。

| 输入 | pad | CPU 接缝 | CPU 内部其余 | NPU 接缝 | NPU 内部其余 | NPU 外沿 | NPU 对 CPU 全图 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 板卡图 | 0 | 6.11713 | 0.28776 | 6.09720 | 0.28836 | 0.47405 | 0.08093 |
| 板卡图 | 8 | 0.92379 | 0.05220 | 0.92373 | 0.05360 | 0.47716 | 0.08096 |
| 板卡图 | 16 | 0.25628 | 0.00674 | 0.25843 | 0.00829 | 0.52946 | 0.08038 |
| 板卡图 | 32 | 0.00000 | 0.00000 | 0.00032 | 0.00000 | 0.53250 | 0.08081 |
| 自然图 | 0 | 3.32200 | 0.30314 | 3.31245 | 0.30307 | 0.47005 | 0.06181 |
| 自然图 | 8 | 0.76213 | 0.07962 | 0.76046 | 0.08013 | 0.79038 | 0.06226 |
| 自然图 | 16 | 0.20867 | 0.01078 | 0.20880 | 0.01157 | 0.78331 | 0.06210 |
| 自然图 | 32 | 0.00001 | 0.00000 | 0.00020 | 0.00000 | 0.77819 | 0.06204 |

![两处拼接位置的等比例放大图](assets/seams.png)

![四档 NPU 分块与对应整图结果的固定色标差异图](assets/heatmap.png)

热图对每个像素的三通道取平均绝对差，显示时对 2 × 2 像素取均值，色标上限统一为 8。亮度只反映与整图推理的偏差。

### 跨后端误差

同一输入、同一分块档位和相同拼接规则下，用 NPU 与同板 CPU 的完整输出逐像素比较。以 pad 16 为例，板卡图和 24 张自然图的 8 位通道 MAE 分别为 0.0804 与 0.0621，最大绝对差均为 4。这种比较检查输出一致性，只有与已知高清原图比较才能判断重建质量。

### 与参考图的差异

板卡清晰图由 [pattern.py](scripts/pattern.py) 以三倍绘图尺寸生成，再用 LANCZOS 降到 1280 × 960。24 张自然图分别取自已确认 CC0 的独立源图，按方向转正、等比例居中裁剪，统一成 1024 × 768 参考图。两组均用双三次缩到各自宽高的四分之一。对照组直接把小图用双三次插值放回原尺寸。

各图用整幅 RGB 通道均方误差计算 `PSNR = 10 log10(255² / MSE)`。SSIM 采用 11 × 11 高斯窗口、σ = 1.5、总体协方差、每通道范围 255，通道取均值。每个指标先逐图计算，再对同一组图等权平均。最右两列为该指标高于同图插值基线的张数。

| 输入 | 方法 | PSNR dB | SSIM | PSNR 更高 | SSIM 更高 |
| --- | --- | --- | --- | --- | --- |
| 板卡图 | 双三次 | 21.826 | 0.81976 | — | — |
| 板卡图 | NPU 整图 | 21.992 | 0.87566 | 1 / 1 | 1 / 1 |
| 板卡图 | NPU pad 16 | 21.951 | 0.87556 | 1 / 1 | 1 / 1 |
| 自然图 | 双三次 | 29.622 | 0.83278 | — | — |
| 自然图 | NPU 整图 | 27.379 | 0.80475 | 1 / 24 | 2 / 24 |
| 自然图 | NPU pad 16 | 27.301 | 0.80308 | 1 / 24 | 1 / 24 |

![自然图逐张的 PSNR 与 SSIM 相对双三次插值差值](assets/quality.png)

板卡图采用 pad 16 时，两项指标都略高于双三次插值。自然图上，两项均值都低于插值。只有 photo19 的 PSNR 高于插值，只有 photo12 的 SSIM 高于插值。受控的双三次退化只覆盖一种情形，不能直接推广到噪声、JPEG 压缩或运动模糊。清晰的轮廓与像素还原准确性应分开判断。

![蝴蝶样本中触角及细小纹理的同尺度对照](assets/butterfly.png)

查看 photo05 的[原始输入](assets/photos/photo05.png)、[模型放大图](assets/npu_16_photo05.png)和[高清参考](assets/reference_photo05.png)。留意触角和翼缘，不能把模型补出的纹理视作原图证据。

## 同板计时和资源

主计时每轮打乱四档 pad，CPU 和 NPU 使用相同的文件顺序，8 轮内首发顺序各占一半。每个独立进程先预热 2 次，再处理 24 张不同照片和 3 次板卡图。随机种子 731042，64 个进程，预热 128 次，保留 1,728 个整图请求。两类输入分开统计，每个后端每档有 24 次板卡图和 192 次自然图。照片的 P95 也包含图片内容差异。P50 与 P95 均按排序位置 `(n−1) × p` 线性插值。

从内存中的压缩图片字节开始，计至整张 PNG 编码完成，含解码、切块、显式复制、推理、拼接、编码及调度开销。模型加载、文件读写、输出摘要和校验不计入。板上报告 `ACL_DEVICE`，输入拷贝使用 D2D，输出由 `ptr_to_bytes` 读取，这里没有离散加速卡的 PCIe 往返。CPU 不计显式设备复制。加载及设备准备时间单列于[附录](results/tables.md)。

| 输入 | pad | 面积倍数 | CPU P50 / P95 ms | NPU P50 / P95 ms | 图/秒 CPU / NPU | P50 倍数 |
| --- | --- | --- | --- | --- | --- | --- |
| 板卡图 | 0 | 1.280 | 7062.9 / 7206.3 | 399.8 / 420.1 | 0.142 / 2.484 | 17.67 |
| 板卡图 | 8 | 1.620 | 9005.7 / 9100.7 | 429.4 / 454.2 | 0.111 / 2.304 | 20.97 |
| 板卡图 | 16 | 2.000 | 11055.5 / 11228.6 | 471.2 / 498.7 | 0.090 / 2.104 | 23.46 |
| 板卡图 | 32 | 2.880 | 15682.5 / 15817.1 | 516.9 / 531.1 | 0.064 / 1.932 | 30.34 |
| 自然图 | 0 | 1.333 | 4755.6 / 4874.7 | 317.4 / 338.3 | 0.210 / 3.181 | 14.98 |
| 自然图 | 8 | 1.688 | 6046.1 / 6188.6 | 336.9 / 366.3 | 0.165 / 2.969 | 17.95 |
| 自然图 | 16 | 2.083 | 7423.1 / 7551.6 | 366.0 / 384.5 | 0.135 / 2.752 | 20.28 |
| 自然图 | 32 | 3.000 | 10512.2 / 10634.6 | 397.4 / 419.5 | 0.095 / 2.524 | 26.45 |

面积倍数为实际送入模型的像素数除以原图像素数，包含末块补齐。因此即使 pad 为 0，输入面积也可能大于整图。吞吐以请求数除以总耗时，P50 倍数为 CPU 中位数除以 NPU 中位数。

![两种输入与四档上下文的 CPU 和 NPU 端到端耗时](assets/latency.png)

![计时阶段的组成](assets/stages.png)

以板卡图 pad 16 为例，CPU 与 NPU 的推理阶段中位数分别为 10703.3 和 109.2 ms。NPU 路径所有板卡图合计耗时中，同步执行占 23.2%，PNG 编码占 59.1%。这两项以各阶段耗时总和除以整图耗时总和计算。

在这一档，CPU 创建 ORT 会话的中位用时为 30.2 ms。NPU 从初始化到缓冲区就绪用 1259.5 ms，其中加载 OM 的中位用时为 218.1 ms。两者都不含启动解释器、导入模块和预先校验文件。CPU 与 NPU 各自 8 个混合输入进程的峰值 RSS 中位数分别为 124.8 和 568.3 MiB。RSS 包含 Python 和图片缓冲区，不能据此推算 NPU 的设备内存。正式组间记录的温度为 55–58 ℃。

板上 4 个 CPU 在线，实验进程可用 0–2，运行优先级调低到 nice 10。保留服务正常运行时的环境。实验前为 `80E3A203` 采集告警，387 个 2 MiB 大页没有空闲页，未调整系统大页。功耗读数不可信，不作能效结论。每组前后查看温度、告警、内存和日志分区余量。[正式状态记录](measurements/formal/health.jsonl)和[环境记录](measurements/platform.json)可单独查看。

## 从头复跑完整矩阵

### 1. 电脑端准备

另起目录，保留发布数据不动。下面从公开项目根目录执行。已有导出和分析依赖时，可分别指定对应解释器。脚本将完整实验的 24 个固定低分辨率输入复制到新目录。

```powershell
python -B scripts/workspace.py ..\sr-run --full
Set-Location ..\sr-run
python -m venv .export
$ep = ".\.export\Scripts\python.exe"
& $ep -m pip install -r requirements-export.txt
& $ep -B scripts/fetch.py
& $ep -B scripts/export.py
& $ep -B scripts/workspace.py kit --deploy --full
& $ep -m pip download --dest kit/wheels --no-deps --require-hashes --only-binary=:all: --platform manylinux2014_aarch64 --platform manylinux_2_28_aarch64 --implementation cp --python-version 3.10 --abi cp310 -r requirements-cann.txt -r requirements-board.txt
if ($LASTEXITCODE -ne 0) { throw "板端依赖没有备齐" }
ssh aipro "test ! -e sr-run"
if ($LASTEXITCODE -ne 0) { throw "板端需要一个新目录" }
scp -r kit aipro:sr-run
```

将 `aipro` 换成开发板的 SSH 配置名。`--deploy` 只带 ONNX、校验张量、脚本、板端依赖清单与输入资料。随后 `pip download` 在 `kit/wheels` 放入 32 个校验过的 AArch64 或通用 Python 安装包。`board_setup.sh` 发现此目录时只从本地安装。若只需要重做板卡输入，可以在安装 Pillow 的电脑上执行 `python -B scripts/pattern.py ../sr-chart`，需提供 `CJK_FONT`、`CJK_BOLD` 和 `MONO` 或保留 Windows 默认字体。正式对照使用随项目提供的固定输入，避免不同字体改变像素。

### 2. 开发板上编译与运行

登录板端 Bash，确认可用空间和监控状态。六个模型仅用于完整对照。`compile.py` 参数取高 × 宽，最后两档分别对应自然图与板卡图的整图基准。

```bash
cd ~/sr-run
npu-smi info
df -h . /var/log
bash scripts/board_setup.sh
source .board/bin/activate
source scripts/env.sh
nice -n 10 python -B scripts/compile.py 160x160 128x128 144x144 192x192 192x256 240x320
python -B scripts/check.py measurements/check
python -B scripts/probes.py measurements/check
python -B scripts/compat.py measurements/compat.json
nice -n 10 python -B scripts/measure.py pilot measurements/pilot
python -B scripts/pilot.py measurements/pilot
nice -n 10 python -B scripts/measure.py quality measurements/quality
nice -n 10 python -B scripts/measure.py formal measurements/formal
```

[measure.py](scripts/measure.py) 按 [plan.py](scripts/plan.py) 逐组执行，检测到新告警或资源低于本次保护阈值便停止。先看失败日志与已写出的记录，重试应使用新输出目录。实际 ATC 耗时与 OM 大小见[完整表](results/tables.md)。重新编译得到的 OM 可能因工具环境不同而哈希不同，应与本轮的形状记录配套使用。

### 3. 取回结果与质量参考

回到新建的 `sr-run`，取回板端的编译记录和三个阶段的数据。板端不需要安装 scikit-image。**只有从原始 JPEG 重建 24 张高清参考图这一步需要额外准备图像环境**。部署、测时、离线复核公开数据和重绘均可直接使用项目里的输入。

同一版本的 Pillow 可以连接不同的 JPEG 解码库和 PNG 压缩库。在本机上用 PyPI 的 Pillow 11.3.0 替换生成参考图时所用的 Conda 构建，24 张高清图中有 22 张的部分像素改变，所有 PNG 的文件摘要都改变了。下面在 Windows x64 上固定构建版本，使用单独的 `.photo` 目录。实测重新生成的 24 对图片与随附清单逐字节吻合。后续统计和绘图继续使用独立的 `.analysis` 环境。

```powershell
python -m venv .analysis
$ap = ".\.analysis\Scripts\python.exe"
& $ap -m pip install -r requirements-analysis.txt
scp "aipro:sr-run/measurements/x4_*.json" measurements/
scp -r aipro:sr-run/measurements/check aipro:sr-run/measurements/pilot aipro:sr-run/measurements/quality aipro:sr-run/measurements/formal measurements/
conda create --solver classic --no-default-packages --override-channels -c https://repo.anaconda.com/pkgs/main -p .photo --no-shortcuts -y python=3.13.5=h286a616_100_cp313 pillow=11.3.0=py313hb328d1f_0 jpeg=9f=ha349fce_0 zlib=1.2.13=h500123d_2 freetype=2.13.3=h0620614_0
& .\.photo\python.exe -X utf8 -B scripts/photos.py
& $ap -X utf8 -B scripts/probes.py measurements/check
& $ap -X utf8 -B scripts/quality.py measurements/quality --out measurements/quality.jsonl
& $ap -X utf8 -B scripts/quality.py measurements/quality
& $ap -X utf8 -B scripts/images.py --capture --out assets
& $ap -X utf8 -B scripts/images.py --check
& $ap -X utf8 -B scripts/analysis.py --out results
& $ap -X utf8 -B scripts/tables.py --out results/tables.md
& $ap -X utf8 -B scripts/plot.py --out assets
```

`photos.py` 根据[来源清单](measurements/photos.json)重新获取 JPEG，并核验内容、尺寸和方向。已有缓存时可加 `--offline`。所有输出与参考图都会按对应记录校验 SHA-256。公开校验器对应这台板和本文的固定实验条件。更换 CANN、库版本、字体或亲和性时，应保存新一轮独立数据并重新检查假设。
