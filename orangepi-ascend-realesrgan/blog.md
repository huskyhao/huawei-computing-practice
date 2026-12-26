# 昇腾 310B1 部署Real-ESRGAN 实战

我给项目 README 画了一张开发板示意图。把它缩到 320 像素宽，放在段落旁边刚好。可要把这张小图单独铺到 1280 像素宽，右侧接口里的金色触点就糊在了一起，芯片下面那行小字也很难辨认。

我想看看 Real-ESRGAN 能把这些地方处理成什么样。它有一个适合普通图片的轻量四倍模型，我就拿手边的香橙派 AIpro，试着让板上的昇腾 310B1 来跑。为了有个准头，我保留了自己画的 1280 × 960 原图，用双三次插值把它缩到 320 × 240。下面从这张小图开始，最后再把原图拿来对照。图中的接口和走线只用于观察放大效果。

## 一、部署环境

我在电脑上把 PyTorch 模型导成 ONNX，在板上把 ONNX 编译成 OM，再用 pyACL 加载 OM。板上不需要装 PyTorch。

| 位置 | 我用的环境 |
| --- | --- |
| 电脑 | Windows x64，Python 3.13.5，PyTorch 2.7.1 CPU，ONNX 1.18.0，ONNX Runtime 1.22.1 |
| 香橙派 AIpro | 昇腾 310B1，Ubuntu 22.04.3 LTS，Python 3.10.12，CANN 8.0.0 |
| 板上图片处理与核对 | NumPy 1.24.0，Pillow 11.3.0，ONNX Runtime 1.18.1 |

电脑上准备好 Git、Python、curl 和 OpenSSH。板上要已有匹配的驱动、CANN Toolkit、算子包和 pyACL，系统 Python 能调用 pip。示例图片和脚本随项目提供，权重稍后下载。我把下面的 SSH 目标写成 `aipro`，换成你能登录开发板的 SSH 配置名即可。

先在电脑的 PowerShell 里检查一下。

```powershell
python --version
ssh aipro "python3 -V && python3 -m pip --version && npu-smi info && df -h . /var/log"
```

我在设备列表里看到的是 `310B1`。这块板已有 `80E3A203` 电流采集告警，后面的推理返回值和输出都做了单独核验，面板上的 0 W 没有用来计算功耗。

## 二、部署 Real-ESRGAN

### 1. 取出项目，建一个独立目录

在电脑上打开一个新目录，继续用同一个 PowerShell 窗口。仓库里已经有实测记录，`workspace.py` 会把脚本和示例输入复制到新的 `sr4` 下，后续生成的文件都放在这里。

```powershell
git clone --depth 1 --filter=blob:none --sparse https://github.com/huskyhao/huawei-computing-practice.git
git -C huawei-computing-practice sparse-checkout set orangepi-ascend-realesrgan
python -B huawei-computing-practice\orangepi-ascend-realesrgan\scripts\workspace.py sr4
Set-Location sr4
python -m venv .export
$py = ".\.export\Scripts\python.exe"
& $py -m pip install -r requirements-export.txt
```

现在可以打开 `assets/input.png` 看一眼，确认用的是开头那张小图。

### 2. 下载权重，核对模型定义

```powershell
& $py -B scripts/fetch.py
```

我选的是 `realesr-general-x4v3`。这个模型可以按降噪强度混合两份权重，我把强度固定为 1，只用 general 这一份。脚本还会从固定提交下载 `srvgg_arch.py`，里面是构建网络用的 `SRVGGNetCompact`。

两个文件都会存入 `models`。我下载时碰到过连接超时，脚本会重试，必要时从同一发布资产的 GitHub API 取回权重。等两行都有 `OK` 再往下走，权重的 SHA-256 以 `8dc7edb9ac80` 开头。文件内容对不上时，先检查下载结果。

### 3. 导出 ONNX，先在电脑上验一次

```powershell
& $py -B scripts/export.py
```

我只去掉了模型类上用于 BasicSR 注册的装饰器，保留原来的前向计算，严格匹配权重。导出的 `models/x4.onnx` 使用 opset 13，输入名叫 `rgb`，批量为 1，通道数为 3，高和宽先保持动态。

脚本会检查 ONNX 图，再把相同的 RGB 数组交给 PyTorch 和 ONNX Runtime。我用了三种尺寸，输出宽高都变成四倍，浮点结果的最大绝对差约为 `4.83 × 10⁻⁶`。

接着我把模型、彩色校验数据和板端依赖放进 `kit`。下面的 `pip download` 只下载，不安装。这里要填开发板的 AArch64 和 Python 3.10。这样传完文件，板上不用再联网装包。

```powershell
& $py -B scripts/workspace.py kit --deploy
& $py -m pip download --dest kit/wheels --no-deps --require-hashes --only-binary=:all: `
    --platform manylinux2014_aarch64 --platform manylinux_2_28_aarch64 `
    --implementation cp --python-version 3.10 --abi cp310 `
    -r requirements-cann.txt -r requirements-board.txt
if ($LASTEXITCODE -ne 0) { throw "板端依赖没有备齐" }
ssh aipro "test ! -e sr4"
if ($LASTEXITCODE -ne 0) { throw "请检查连接，板端 sr4 必须是新目录" }
scp -r kit aipro:sr4
ssh aipro
```

### 4. 在板上把 ONNX 编译成 OM

接下来的命令都在香橙派的 Bash 里执行。进入刚传上来的目录，给图片处理和模型转换单独准备 Python 环境。

```bash
cd ~/sr4
bash scripts/board_setup.sh
source .board/bin/activate
source scripts/env.sh
command -v atc
python -B -c "import acl, numpy, PIL; print(numpy.__version__, PIL.__version__)"
```

我这块板的系统 Python 缺少 `ensurepip`。准备脚本用 `--without-pip` 创建虚拟环境，借系统 pip 校验 AArch64 安装包的 SHA-256，把依赖装到当前目录的 `.deps`，再加载 CANN 自带的 pyACL。安装只做一次。重新登录后进到这个目录，重复两条 `source` 命令即可。

我先编一个能处理 160 × 160 输入块的模型。

```bash
python -B scripts/compile.py 160x160
```

这条命令会进入独立的编译目录，实际调用的 ATC 参数如下。脚本已经执行过，无需再敲一遍。

```bash
atc --model=../../models/x4.onnx --framework=5 \
    --input_format=NCHW --input_shape=rgb:1,3,160,160 \
    --soc_version=Ascend310B1 --output=../../models/x4_160x160
```

`rgb` 必须和导出时的输入名一致。`1,3,160,160` 依次是批量、通道、高、宽。模型每次输出 640 × 640 像素，稍后会把这些图块拼成一张图。

我第一次编译在卷积算子处报了 `E40021`，往前翻日志看到编译进程读到空字符串。后来我给每个尺寸单独指定工作目录、缓存目录和临时目录，把编译并行度限制为 1，六种尺寸都编过了。这几项一起调整过，无法单独归因。脚本里已经包含这些设置。

换到层级更深的目录复跑时，我又遇到 `EC0009`。最后一行提示资源不足，往上找却能看到 `AF_UNIX path too long`。编译进程要在临时目录里创建本地套接字，路径太长会失败。现在脚本会自动选短一些的临时路径。如果仍然提示路径过长，就像上面那样把项目直接放在主目录下的 `sr4`。

160 × 160 这一档我第一次成功编译用了约 4 分钟。看到 `x4_160x160 OK` 后，确认 `models/x4_160x160.om` 和 `measurements/x4_160x160.json` 都在。后者记录了这个 OM 的摘要，加载时会再核对一次。如果编译失败，日志在 `logs/atc_x4_160x160/atc.log`。

### 5. 用 pyACL 跑通彩色样例

```bash
python -B scripts/check.py measurements/check
```

我先用导出时带过来的红、绿、蓝色块检查通道顺序。脚本把 RGB 像素除以 255，转成连续的 NCHW 浮点数组，再走 `scripts/engine.py` 里的推理流程。它选择设备 0，建立上下文，用 `acl.mdl.load_from_file` 加载 OM，按模型描述分配输入输出缓冲区，最后调用 `acl.mdl.execute` 同步执行。

这里有个容易照搬错的地方。板上查到的运行模式为 `ACL_DEVICE`，输入采用设备内复制，输出用 `acl.util.ptr_to_bytes` 读回。脚本会检查模式，遇到不同的设备环境会停下来提示。

我把 `NPU.run` 里真正送入一块图片的几行摘出来。这里的 `self.x` 和 `self.y` 是加载模型时就准备好的缓冲区和数据集，后续每块都能复用。下面省去了计时，不用额外执行。

```python
payload = rgb.tobytes()
require(acl.rt.memcpy(self.x.ptr, self.x.size, acl.util.bytes_to_ptr(payload),
                      len(payload), 3), "D2D input")
self.execute_rc = require(acl.mdl.execute(self.model, self.x.ds, self.y.ds), "execute")
raw = acl.util.ptr_to_bytes(self.y.ptr, self.y.size)
result = np.frombuffer(raw, np.float32).reshape(self.y.shape)
```

最后一个复制参数 `3` 表示设备内复制。`require` 会检查返回码，出错时停在具体的那一步。取回的浮点结果还要裁边、限制到 0 至 1、乘以 255 并四舍五入，才能写成 8 位图片。

我这次的 `load_rc` 和 `execute_rc` 都是 0。蓝色块的同一位置，PyTorch 和板端 CPU 读到的 RGB 是 `(28, 9, 241)`，NPU 是 `(28, 9, 242)`。脚本还会试灰度图、带透明度的图片和长宽不等的图片，最后应打印 `PASS 9 NPU calls`。

## 三、放大自己的图片

我用下面这条命令放大开头的板卡图。

```bash
python -B scripts/upscale.py assets/input.png output/board.png --pad 16
```

第一个路径是输入，第二个路径是准备生成的 PNG。默认走 NPU。终端里可以看到 `tiles` 为 6，`output` 为 `[1280, 960]`。换成自己的照片时，把第一个路径换成照片路径，第二个换成新的 `.png` 文件名。已有文件不会被覆盖。读照片时会先按 EXIF 方向转正，带透明度的图片则把透明通道单独用双三次插值放大。

为什么 320 × 240 的图能交给 160 × 160 的模型？我把每块真正要保留的范围定为 128 × 128。这张图横向切三块、纵向切两块。假设一条走线刚好穿过块边缘，只看块内像素，模型就看不到走线在另一侧如何延续。

所以我在每边多读 16 像素，送进去的是 `128 + 2 × 16 = 160`。放大后每边裁掉 64 像素，只拼中间的有效部分。图像外面没有邻居，就复制边缘像素补足，最后一行和一列只取原图实际覆盖的部分。

我把 `--pad 16` 作为日常起点。想让接缝处更接近一次性整图推理，可以试试 `--pad 32`。这时输入边长变成 192，先编对应的 OM。块数不变，模型处理的像素数比前一档多 44%。

```bash
python -B scripts/compile.py 192x192
python -B scripts/upscale.py assets/input.png output/board-pad32.png --pad 32
```

最后在板上输入 `exit` 回到电脑的 PowerShell，把生成的图取回来。

```powershell
scp aipro:sr4/output/board.png .\board.png
```

## 四、最终效果

先看完整的 320 × 240 输入图。

![板卡示意图的 320 × 240 输入](assets/input.png)

下面是板上用 `--pad 16` 生成的 1280 × 960 PNG。

![昇腾 310B1 实际输出的四倍放大图](assets/npu_16_board.png)

网页会把大图缩到栏宽里。我把双三次插值、NPU 放大和高清原图放在一起，每一行都从相同坐标裁出相同大小的区域，方便看细节。

![同位置同尺度的接口、芯片文字和细线对照，左为双三次，中为 NPU，右为高清原图](assets/details.png)

第一行看右侧接口。中间一列的金色触点能一根根分开，蓝色舌片和外框的边缘也更利落。往左看几条走线交叉的地方，原图里笔直的线在模型输出中有些弯了。

第二行的 `X4` 很清楚。再看它下面两行小字，高清原图里写的是 `IMAGE CORE` 和 `A7 B8 3C D6`，中间一列已经把几个字符画成了别的形状。第三行的斜线比插值结果醒目，但下方的线宽标注已经不能照着读了。

这张图放大一次要多久？我在同一块板上，固定每边 16 像素上下文，模型加载和预热后各处理 24 次。下面从内存里解码输入 PNG 开始，到拼接并编码出完整 PNG 结束，包含 NPU 路径的输入输出拷贝，不含模型加载和磁盘读写。单次运行命令还要加上启动与加载时间。

| 同板路径 | 输入 | 输出 | 分块数 | 整图 P50 | 整图 P95 |
| --- | --- | --- | --- | --- | --- |
| NPU · pyACL | 320 × 240 | 1280 × 960 | 6 | 0.471 秒 | 0.499 秒 |
| CPU · ORT 两线程 | 320 × 240 | 1280 × 960 | 6 | 11.055 秒 | 11.229 秒 |

如果 README 只需要一眼看清板卡和接口的轮廓，我会用这张放大图。真要让读者照着找接口，我会用保留下来的高清原图，或者在放大后的底图上重新排一层文字。尤其是型号和引脚编号，我不会从生成的小字里猜。

[配套项目](https://github.com/huskyhao/huawei-computing-practice/tree/main/orangepi-ascend-realesrgan) · [输入小图](https://github.com/huskyhao/huawei-computing-practice/blob/main/orangepi-ascend-realesrgan/assets/input.png) · [双三次插值](https://github.com/huskyhao/huawei-computing-practice/blob/main/orangepi-ascend-realesrgan/assets/bicubic.png) · [NPU 原尺寸输出](https://github.com/huskyhao/huawei-computing-practice/blob/main/orangepi-ascend-realesrgan/assets/npu_16_board.png) · [高清参考图](https://github.com/huskyhao/huawei-computing-practice/blob/main/orangepi-ascend-realesrgan/assets/reference.png)
