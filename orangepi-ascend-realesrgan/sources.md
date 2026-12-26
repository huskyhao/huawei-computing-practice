# Real-ESRGAN 部署资料、版本和素材来源

## 模型

- Wang、Xie、Dong 与 Shan 的原论文 [Real-ESRGAN: Training Real-World Blind Super-Resolution with Pure Synthetic Data](https://arxiv.org/abs/2107.10833) 介绍训练退化模型与真实场景盲超分。本文使用后续发布的轻量 SRVGG 网络，仅做推理。这里的受控双三次降采样不能代表论文中的退化分布。
- 取 [Real-ESRGAN 官方仓库固定版本](https://github.com/xinntao/Real-ESRGAN/tree/a4abfb2979a7bbff3f69f58f58ae324608821e27)。[入口脚本](https://github.com/xinntao/Real-ESRGAN/blob/a4abfb2979a7bbff3f69f58f58ae324608821e27/inference_realesrgan.py) 决定通道数、32 个中间卷积和 PReLU，并规定降噪强度与两份权重的混合方式。这里固定为 1，只加载 general 这一份。模型实际前向计算取自 [SRVGGNetCompact 定义](https://github.com/xinntao/Real-ESRGAN/blob/a4abfb2979a7bbff3f69f58f58ae324608821e27/realesrgan/archs/srvgg_arch.py)。
- [上游 tile_process](https://github.com/xinntao/Real-ESRGAN/blob/a4abfb2979a7bbff3f69f58f58ae324608821e27/realesrgan/utils.py) 确定有效块位置、带上下文的输入和裁回区域。本项目自己实现固定形状切片，外沿复制边缘值，未使用上游的全局预填充。透明度另走双三次插值。
- [官方发布页](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) 提供 [general x4v3 权重](https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth)，对应 [GitHub 发布资产 76259217](https://api.github.com/repos/xinntao/Real-ESRGAN/releases/assets/76259217)。[获取脚本](scripts/fetch.py) 对这两个入口采取相同的内容校验。下表为本次取得的文件指纹，用来固定输入，未将其当作发布者的数字签名。
- [上游代码许可](https://github.com/xinntao/Real-ESRGAN/blob/a4abfb2979a7bbff3f69f58f58ae324608821e27/LICENSE) 为 BSD 3-Clause。发布资产说明没有另列该检查点的独立再分发条款。公开项目仅给出来源与转换方法，未附上游源码、权重或衍生模型。使用权重时请核对上游许可及用途限制。

| 文件 | SHA-256 |
| --- | --- |
| realesr-general-x4v3.pth | `8dc7edb9ac80ccdc30c3a5dca6616509367f05fbc184ad95b731f05bece96292` |
| srvgg_arch.py | `7419a75e789ca09295266563d74a6d7c08d6c24502af6b0a919b1811d0a0be59` |
| x4.onnx | `fdd85ffa03d6a07f926b17d2d8c19b7fb46f073280a0bfa13a6bc0adc3f13264` |

导出器、算子计数、探针哈希和逐尺寸误差见 [export.json](measurements/export.json)。各 OM 的实际参数和哈希保存在 measurements 里以 `x4_` 开头的六份记录中。

## 运行接口

- [ONNX DepthToSpace](https://onnx.ai/onnx/operators/onnx__DepthToSpace.html) 用于核对通道重排。[ONNX Runtime 线程管理](https://onnxruntime.ai/docs/performance/tune-performance/threading.html) 用于设置 CPU 会话内并行度、顺序执行和等待策略。
- [CANN 8.0 系列 ONNX 转 OM 示例](https://www.hiascend.com/doc_center/source/zh/CANNCommunityEdition/80RC3alpha003/quickstart/quickstart/quickstart_18_0010.html) 与 [AscendCL 应用软件开发指南 Python 版](https://www.hiascend.com/doc_center/source/zh/canncommercial/80RC3/developmentguide/appdevg/aclpythondevg/CANN%208.0.RC3%20AscendCL%E5%BA%94%E7%94%A8%E8%BD%AF%E4%BB%B6%E5%BC%80%E5%8F%91%E6%8C%87%E5%8D%97%20%28Python%29%2001.pdf#page=71) 用于核对 ATC、运行模式和内存方向。文档小版本与实机不同。实测采用已安装的 CANN 8.0.0，形状、类型、返回码以 [pyACL 实测](measurements/check/check.json) 为准。没有向仓库复制 CANN 或板端动态库。
- [Pillow ImageOps](https://pillow.readthedocs.io/en/stable/reference/ImageOps.html) 用于 EXIF 方向与等比例中心裁取。SSIM 参考 [Wang 等的原始论文与实现说明](https://www.cns.nyu.edu/~lcv/ssim/) 及 [scikit-image 0.25.2 指标文档](https://scikit-image.org/docs/0.25.x/api/skimage.metrics.html)。本项目对 RGB 各通道计算并平均，具体参数见 [quality.py](scripts/quality.py)。

## 图片和分享范围

板卡[高清参考图](assets/reference.png)和[低分辨率输入](assets/input.png)由 [pattern.py](scripts/pattern.py) 自制。图中信号线、接口和文字是分辨率测试图案，不提供任何实际引脚信息。字体取自制图电脑，仓库不分发字体文件。

制图时固定 Pillow 的 BASIC 排版。Windows 的 Conda 构建使用 FreeType 2.13.3、JPEG 9f 和 zlib 1.2.13。全新环境重建后，板卡图的两份 PNG 和照片的 48 份 PNG 全部通过文件摘要检查。使用另一套带 libraqm 和 zlib-ng 的 Pillow 时，锁定排版后同字体下板卡图 RGB 字节完全相同，PNG 文件仍可能不同。具体环境和命令见 [README](README.md)。

24 张照片各来自一个独立文件，选自 [Wikimedia Commons 的 CC-Zero 分类](https://commons.wikimedia.org/wiki/Category:CC-Zero)。逐页核对 imageinfo 返回的许可短名 CC0、许可链接与署名要求，并校验下载文件的 SHA-1 和 SHA-256。[许可记录](measurements/commons.json) 按编号提供每个文件的页面链接和原始摘要，[原文件清单](measurements/photos.json) 记录下载路径、字节数和尺寸。实际使用时遵循 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)，同时注意其未涵盖的第三方权益。

[蝴蝶样例](https://commons.wikimedia.org/?curid=74182792) 对应 photo05。所有照片统一应用方向、中心裁取、LANCZOS 缩放和双三次降采样，去除 EXIF 等源文件元数据，像素文件另记在[处理清单](measurements/prepared.json)。公开材料保留低分辨率输入和选定的对照图，原始 JPEG 可按哈希重新取得。源站更新导致哈希变化时脚本会停止。
