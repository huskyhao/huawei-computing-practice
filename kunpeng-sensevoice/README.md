# 鲲鹏 AArch64 的 SenseVoiceSmall 离线转写

[技术博客](blog.md) · [分类与标签](metadata.json) · [模型与数据来源](sources.md) · [精度](assets/accuracy.png) · [线程对比](assets/threads.png) · [批量转写](assets/workers.png) · [工作进程时间线](assets/dispatch.png)

用 ONNX Runtime CPUExecutionProvider 运行两个同源的 SenseVoiceSmall 导出图，比较 945 条普通话朗读的字错率、五档算子内线程数，以及不同进程分配与任务入队顺序对 16 核吞吐的影响。脚本支持在同一进程连续处理多个 WAV，也能将一批文件分给独立常驻进程。全部语音来自 Google FLEURS，试听为真实输入的 PCM16 格式转换，授权为 CC BY 4.0。

[遗址提示](assets/heritage.wav) · [鸟类羽毛](assets/feathers.wav) · [昆虫学术语](assets/insects.wav) · [画面宽高比](assets/ratio.wav) · [原句、转写与摘要](measurements/examples.json)

## 普通电脑上复核结果

在当前项目目录以 Python 3.12 或更高版本运行，不需要音频包、模型、网络或鲲鹏硬件。请勿启用 `-O`。

```bash
python -B scripts/verify.py
python -B scripts/score.py
python -B scripts/stats.py
python -B scripts/workers_stats.py
python -B scripts/dispatch_stats.py
```

第一条检查清单、图结构记录、文章表格和 WAV。其余依次从逐条转写重算 CER 与分组区间，检查串行请求计划和时间，核对并发任务去重、核分配与吞吐。安装 RapidFuzz 3.14.3 后还可执行 `python -B scripts/edit_check.py`，用另一份实现复核所有预测和一组最优对齐。最优对齐未必唯一，CER 使用最小总编辑数。

绘图另需 NumPy、Matplotlib 3.10.6 和中文字体。默认用微软雅黑，其他字体请设置 `CJK_FONT` 指向字体文件。

```bash
python -B scripts/plot.py --out redrawn
```

## 部署与使用

硬件重跑时在新目录放置本项目的 `scripts/`、`requirements.txt`、`samples/` 和 `assets/`。保留仓库的原始数据不动。以下命令在新目录根部通过 Bash 执行。实测系统是 NixOS AArch64，需要 curl、sha256sum、taskset、CPython 3.12、uv、C++ 和 zlib 运行库。建议为完整实验预留数 GiB 磁盘以及容纳多个常驻模型的内存。

### 1. 独立环境与模型

```bash
bash scripts/install.sh
source scripts/env.sh
bash scripts/fetch.sh --models-only
python scripts/environment.py
```

[env.sh](scripts/env.sh) 在 NixOS 的 store 内查找已验证版本的 Python、uv、GCC 运行库和 zlib。不同安装可通过 `PYTHON`、`UV`、`CXX_LIB`、`ZLIB_LIB` 指定相应程序或库目录。其他 Linux 默认在 PATH 中取 python3 与 uv。[安装脚本](scripts/install.sh)使用项目内的 `.venv` 和 `.uv-cache`，只装二进制 wheel。源环境无需装 PyTorch。重新打开终端需再次 `source scripts/env.sh`。

[下载程序](scripts/fetch.sh)从固定修订获取 `model.onnx`、`model.int8.onnx` 和 `tokens.txt`，逐个验证 SHA-256。两份图均已由上游导出，无需重复转换或量化。普通话控制 ID、ITN 控制 ID、词表长度与 560 维均值方差参数直接从 ONNX 元数据读取。

### 2. 转写自己的 WAV

```bash
python scripts/asr.py --model int8 --threads 4 assets/heritage.wav assets/feathers.wav
taskset -c 8-23 python scripts/batch.py --workers 4 --threads 4 assets/*.wav
taskset -c 8-23 python scripts/batch.py --workers 4 --threads 4 --longest-first assets/*.wav
taskset -c 8-23 python scripts/asr.py --model fp32 --threads 8 samples/heritage-f32.wav assets/heritage.wav
taskset -c 8-23 python scripts/wave_check.py --out measurements/wave_check.json
```

[单进程入口](scripts/asr.py)每个文件输出一行 JSON，参数可更换成自己的 16 kHz 单声道 WAV。默认用中文、有文本逆归一化、CTC 贪心解码。输出的 `latency_ms` 从已解码采样数组开始，文件打开与模型加载另计。长录音请先按业务语音边界切段。

[批量入口](scripts/batch.py)按命令行文件顺序输出 JSON 行。每个进程绑定一组互不重叠的 CPU 编号并复用一个引擎。启动时检查进程数乘以线程数没有超出亲和性集合。可选 `--longest-first` 用 WAV 头中的帧数排序，先提交长录音，仍按原顺序回传。标准错误单独输出进程池生命周期时间，它包含建池、读文件和退出，与后面的常驻计时口径不同。

**注意波形格式。** [原始浮点 WAV](samples/heritage-f32.wav)与[试听 PCM16](assets/heritage.wav)保留同一条 7.20 秒的朗读。首个文件与语料包内的录音完全相同。两份模型的全量评测均使用原始浮点 WAV。后两条命令直接对照两种输入和解码差异，详见[实机复测](measurements/wave_check.json)。已保存结果的目录可以省略 `--out` 只打印差异。

### 3. 复现字错率和延迟

```bash
lscpu
taskset -pc $$
bash scripts/fetch.sh
python scripts/prepare.py
taskset -c 8-23 python -u scripts/evaluate.py measurements/pilot --pilot
python scripts/score.py measurements/pilot --write --full
taskset -c 8-23 python -u scripts/evaluate.py measurements/quality
python scripts/score.py --write --full
taskset -c 8-23 python -u scripts/bench.py measurements/timing_pilot --pilot
python scripts/stats.py measurements/timing_pilot --write
taskset -c 8-23 python -u scripts/bench.py measurements/formal
python scripts/stats.py --write
```

实测使用 NUMA 0 上的 CPU 8–23。其他服务器应先根据拓扑和当前进程许可选择同一节点的 16 个 CPU。测量目录不覆盖旧结果，如需再次比较请使用新输出目录，并在分析时以 `--quality` 指向对应的逐条结果。

- [模型与样本检查](scripts/prepare.py)仅提取清单中的普通文件，校验采样数、文件名与采样率。图结构数据见 [graphs.json](measurements/graphs.json)，实际系统和 Python 依赖见 [environment.json](measurements/environment.json)。
- [准确度](measurements/quality/transcripts.jsonl)按固定种子重排录音，每条再随机排两种模型，保存参考文本、解码词元、原始预测、字符编辑数和纳秒时间。`--full` 要求原词表和样本索引。`python scripts/examples.py` 可从归档重新核对四条试听样例。
- [正式请求](measurements/formal/requests.csv)以 16 条不同长度的音频安排十种模型与线程组合。每组功能检查后预热 3 次，测 7 轮。会话全部常驻且关闭线程池空转。仅一组处理当前请求，内存高水位属于整个进程。

### 4. 独立启动开销和 16 核吞吐

```bash
taskset -c 8-23 python -u scripts/profile_load.py
taskset -c 8-23 python -u scripts/workers.py measurements/workers
python scripts/workers_stats.py --write
taskset -c 8-23 python -u scripts/dispatch.py measurements/dispatch
python scripts/dispatch_stats.py --write
```

[启动记录](measurements/load.json)来自 10 个独立 Python 子进程，每个子进程仅加载一份图。未清系统页缓存。峰值 RSS 包括 Python 和依赖，不能当成模型文件大小。[进程组实验](measurements/workers/)每组 32 个已解码语音任务，按同一轮的相同顺序入队，包含任务调度和结果回传。进程池预先启动，每次只向一个池派发工作。池之间复用同一批核心，一个池内按进程划分互不重叠的 CPU 集合。控制进程共享这 16 核。

[顺序对照](measurements/dispatch/)沿用相同的 32 个任务和工作函数，另建 4、8、16 个进程的池，分别测试随机与按时长降序入队。所有池提前加载，一次只运行一个池。每种配置预热一批、正式测七批。开始前保证有足够内存容纳 28 份 INT8 会话及波形，切勿把验证用的多池同时常驻设置直接当成生产配置。日常转写只需 `batch.py` 中选定的一个池。

随附[清单](manifest-sha256.txt)只覆盖脱敏文件。原始设备日志、模型二进制、语音归档、完整解包数据、缓存和虚拟环境均未上传。`--write` 只在生成新统计记录时使用。
