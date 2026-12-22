# PP-OCRv4 中文文本行识别 · Orange Pi AIpro

[阅读技术博客](blog.md) · [来源和许可](sources.md) · [分类标签](metadata.json) · [输入示例](assets/examples.png) · [分段耗时](assets/latency.png) · [长单号示例](assets/fields.png)

输入是已裁好、水平排列的单行图。脚本运行于 Ascend310B1 集成设备。板端 CPU 使用 ONNX Runtime 的 CPUExecutionProvider，NPU 使用 CANN、两份静态 OM 与同步 pyACL。端到端计时从内存中已解码的 RGB 图到字符串。此项目不做整页检测、切行、方向分类或版面分析。

## 先在普通电脑复核

在项目根目录使用 Python 3.10 或更新版本，无需模型、NPU 或网络。保留文件原始字节，不要用 Python 优化模式关闭断言。

```bash
python -B scripts/verify.py
python -B scripts/analyze.py --article
python -B scripts/route.py --article
python -B scripts/limits.py --article
python -B scripts/compare.py
```

第一条核对公开清单、输入文件、测量与文章。其余命令依次重算两档宽度的六组结果、选档对照、长单号识别和 CTC 路径差异。正式测量与预实验分开。公开 JSON 保存逐时间步最大类别、用到的类别映射和概率误差摘要。CSV 保存实际顺序、逐条识别文本和计时（纳秒）。本地完整记录额外含完整概率张量，可在有 NumPy 时执行 `python -B scripts/analyze.py --scores` 和 `python -B scripts/compare.py --scores` 复核。

## 在开发板复现

新建空目录，只放入本项目的 `scripts/`、`requirements.txt`、`corpus/` 和 `fields/`，避免覆盖任何历史数据。需要 Ubuntu AArch64、Bash、可用的 CANN 8.0.0 ATC 与 pyACL、设备 0、Python 3.10。先检查设备与进程可用 CPU。实测为控制 CPU 0–2。运行时不会修改绑核设置。

用板上已配好 CANN 编译依赖的 Python 环境，实测使用 NumPy 1.24.0、ONNX 1.16.2、protobuf 3.20.3、packaging 24.2、sympy 1.12 和 mpmath 1.4.1。可预先激活环境或设置 `EXPERIMENT_VENV` 指向其根目录。CANN 安装路径有变化时设置 `ASCEND_SETUP` 指向实际环境脚本。`requirements.txt` 仅列新增的五个固定版本包，按项目安装，不升级 CANN 环境的 NumPy。

```bash
source scripts/env.sh
python -m pip install --no-deps --no-cache-dir --only-binary=:all: --target .deps -r requirements.txt
python -c "import acl, onnx, onnxruntime, numpy, PIL"
python scripts/fetch.py
python -u scripts/build.py
bash scripts/run.sh pilot --pilot --rounds 2 --warmup 3
python scripts/analyze.py pilot --scores --write
bash scripts/run.sh formal
python scripts/analyze.py formal --scores --write
python scripts/read_line.py corpus/00_clean.png corpus/12_clean.png
python scripts/route.py --run
python scripts/limits.py --run
python scripts/compare.py --write
```

模型下载也可在联网电脑执行，将 `models/rec.onnx` 复制到相同相对路径，编译时会再次验证 SHA-256。两次 ATC 转换会将记录写到 `measurements/build.json` 和 `logs/atc*.log`。不同环境得到的 OM 二进制可能不同。每次重做请使用新目录。复现新数据时只在首次统计加 `--write`。原版 `--article` 和清单用于核验随文数据。

识别自己的行图时，将示例命令的参数换成一个或多个图像路径。模型描述写入标准错误，标准输出每行一个 JSON 对象。程序同时常驻两档模型，默认对等高缩放后不超过 160 像素的行选 160，其余选 320，可加 `--width 320` 固定宽度。高分辨率整页图片需先切行。

## 输入、结果与绘图

| 材料 | 内容 |
| --- | --- |
| [主集索引](corpus/index.json)与[生成程序](scripts/corpus.py) | 24 条自拟字段，每条清晰、倾斜加模糊、低分辨率压缩各一张，含尺寸、真值与 SHA-256 |
| [长单号](fields/)与[补测脚本](scripts/limits.py) | 独立的 32 张虚构单号图，检查 CTC 路径长度与重复字符，不并入延迟结果 |
| [构建记录](measurements/build.json)与[环境摘要](measurements/environment.json) | 两份 OM 来自同一个 ONNX，附模型大小、摘要、ATC 参数和实际环境 |
| [预实验](measurements/pilot/)与[正式实验](measurements/formal/) | 72 与 3,888 条独立计时，另有逐图正确性输出和分阶段摘要 |
| [选档对照](measurements/route/)与[单号结果](measurements/fields.json) | 1,944 次实测选档请求和 128 次单号解码 |
| [绘图程序](scripts/plot.py)与[文件清单](manifest-sha256.txt) | 图表读取实测输出。清单不包含自身 |

重绘需 Pillow 11.3.0，先把 [Noto Sans CJK SC Regular](sources.md) 置于 `models/NotoSansCJKsc-Regular.otf`，或将 `CJK_FONT` 指向可用的中文字体。运行 `python -B scripts/plot.py`。独立重建样本需在尚无两个样本目录的副本中依次运行 `python -B scripts/corpus.py` 和 `python -B scripts/limits.py --render`。前者会获取并校验字体。渲染库版本会影响像素和文件摘要，直接复现实验优先用随附样本。

公开材料不含二进制模型、字体、完整概率数组、板端日志、缓存或 Python 环境。实测设备的电流读取有告警，未评估功耗和能效。
