# 鲲鹏上的 Kokoro 中文播报实验

[技术博客](blog.md) · [分类和标签](metadata.json) · [模型、论文与授权](sources.md) · [短句试听](assets/short.wav) · [长句试听](assets/long.wav)

本项目在 AArch64 双路 TaiShan-v110 服务器上部署 Kokoro v1.1-zh 的 INT8 版，使用自带的 zf_001 音色生成中文图书馆播报。对同一 CPU 集合，比较 1、2、4、8 线程串行处理 12 字和 45 字文本时的响应时间、实时率与进程 CPU 成本。使用另一套 Zipformer Small 模型回识生成音频，独立记录文字差异。

## 离线复核

在本项目目录执行，建议使用 Python 3.12 或更高版本。下面的复核只用标准库，无需模型、网络或服务器。

```bash
python -B scripts/analyze.py --article
python -B scripts/replay_stats.py
python -B scripts/verify.py
```

第一项从 [逐请求数据](measurements/formal/requests.csv) 还原随机计划和所有分段时间，复算 [统计结果](measurements/formal/summary.json)、转写的编辑距离，核对文章主表和两份 WAV。第二项重算独立的节点诊断结果。第三项复核正文、样例和随附清单。摘要校验用于验证已发布字节，重新合成时样点、计时和哈希都可能变化。

配图从完整七轮原始数据重绘。已验证的绘图环境为 Python 3.13、Matplotlib 3.10.6 和微软雅黑，其他中文字体可设置环境变量 `CJK_FONT` 指向字体文件。不同环境可能渲染出不同像素。

```bash
python -B scripts/plot.py --out redrawn
```

## 在 AArch64 服务器重跑

### 1. 准备依赖和模型

以 Bash 运行，准备 curl、GNU tar、bzip2、sha256sum、taskset、CPython 3.12 和 uv。实机的 [环境摘要](measurements/environment.json) 记录了版本和硬件。预留足够的内存和约 2 GiB 磁盘空间。实测 NixOS 使用已有的 Nix store 工具，不修改系统配置。

```bash
bash scripts/install.sh
bash scripts/fetch.sh
source scripts/env.sh
lscpu
taskset -pc $$
```

- [env.sh](scripts/env.sh) 在 NixOS 上查找实测版本的 Python、uv、GCC 运行库和 zlib。路径不同时，先用环境变量 `PYTHON`、`UV` 指定可执行文件，`CXX_LIB`、`ZLIB_LIB` 指向含 `libstdc++.so.6` 和 `libz.so.1` 的目录。其他 Linux 默认使用 PATH 里的 python3 和 uv。
- [install.sh](scripts/install.sh) 在项目 `.venv` 内安装 [固定依赖](requirements.txt)，仅使用二进制 wheel。主实验使用 sherpa-onnx-core 自带的 ONNX Runtime。
- [fetch.sh](scripts/fetch.sh) 下载和校验上游已经导出的模型，不需要自行训练或转换。模型、音色向量和识别器共七项 SHA-256 检查。若上游替换归档导致摘要不符，应核查版本和来源后再决定是否另开实验。

### 2. 使用播报脚本

```bash
python scripts/say.py "图书馆即将闭馆，请带好随身物品。" notice.wav --threads 2
```

[say.py](scripts/say.py) 生成 24 kHz 单声道 PCM16 WAV。命令行工具每次启动会加载模型。面向常驻应用可参考 [voice.py](scripts/voice.py)，多次复用 `synthesizer()` 返回的引擎。示例使用中文和标点，未配置日期、电话号码等文本归一化规则，数字宜写成完整汉字。

### 3. 功能检查、预热和正式测量

以下命令仅在 CPU 6–13 可用且属于同一 NUMA 节点时按原样执行。改变 CPU 集合后，对比结果需注明差异。自定义新标签替换 `trial` 和 `precheck`，测量目录不允许覆盖。

```bash
taskset -c 6-13 python -u scripts/check_audio.py measurements/precheck --smoke
taskset -c 6-13 python -u scripts/bench.py measurements/trial --rounds 7
taskset -c 6-13 python -u scripts/check_audio.py measurements/trial
python -B scripts/analyze.py measurements/trial --write --full-audio
python -B scripts/analyze.py measurements/trial --check --full-audio
```

[文本与参数](scripts/plan.py) 固定两段原文。预检查先做单线程合成及回识。确认字音和语义后再运行 [bench.py](scripts/bench.py)。它创建四个常驻引擎，按种子 95471 洗牌，每轮 8 组，记录所有请求和音频。第 0 轮预热，其余七轮进入统计。[check_audio.py](scripts/check_audio.py) 在计时结束后逐个转写 WAV，若任何一条的编辑距离超过原文汉字数的四分之一则报错。该门槛仅用于筛查明显异常，音质仍要结合试听判断。

[run.json](measurements/formal/run.json) 中 `init_ns` 为每个引擎一次构造时间，`max_rss_kib` 为整个测量进程的峰值常驻集。CSV 里 `prep_ns`、`generate_ns`、`wav_ns` 之和精确等于 `total_ns`。`process_ns` 是进程 CPU 时间，`load1` 是请求前的系统一分钟平均负载。`peak`、`rms`、`outside` 描述封装前浮点波形，`digest` 覆盖完整 WAV 字节。结果文件只在运行结束后用于校验和统计。

### 4. 可选的独立 ONNX 节点诊断

该步骤只比较短句的 1 和 8 线程。保持主环境不变，额外的 Python ONNX Runtime wheel 单独放入 `.profile-runtime`。`capture.py` 从同版本的调试输出提取最终 token 序列，运行时关闭静音压缩。`trace_ops.py` 按分段长度选择音色向量，在另一进程回放，保留原始跟踪文件及去标识化的节点耗时。

```bash
"$UV" pip install --target .profile-runtime --system-certs --only-binary=:all: --no-deps onnxruntime==1.27.0
taskset -c 6-13 python scripts/capture.py measurements/probe
PYTHONPATH=.profile-runtime taskset -c 6-13 python scripts/trace_ops.py measurements/probe
taskset -c 6-13 python scripts/check_audio.py measurements/probe
python -B scripts/replay_stats.py measurements/probe --write --full-audio
```

[诊断输入](measurements/replay/input.json) 和 [节点时长](measurements/replay/kernels.csv) 可独立复算。诊断按照 1、8 线程固定顺序，每种配置预热一次并测两次。仅用于分析耗时分布，不能把它的时间从主实验相减来推算前端开销。

## 发布范围

仓库包含源码、必要的数值记录、回识文本、两条原创播报样例和统计图。完整设备日志、ORT 原始 trace、模型包、其他轮次的 WAV、虚拟环境和缓存均不随仓库分发。公开项目保留每次正式输出及预热输出的摘要。`--full-audio` 仅适用于实际保存了全部 WAV 的运行目录。
