# 模型文件放在哪里

下载、导出和转换都要在新建的工作副本里运行。操作顺序见[部署教程](../blog.md)，原始资料及许可说明见[来源](../sources.md)。已有结果只用于核对。

| 生成步骤 | 工作目录下的文件 | 用途 |
| --- | --- | --- |
| `python scripts/fetch.py` | `models/realesr-general-x4v3.pth`、`models/srvgg_arch.py` | 固定权重与模型定义，均检查 SHA-256 |
| `python scripts/export.py` | `models/x4.onnx`、`models/rgb.npy`、`models/torch.npy`、`measurements/export.json` | 动态高宽的 ONNX，以及同一份彩色输入和 PyTorch 参考张量 |
| `python scripts/compile.py 160x160` | `models/x4_160x160.om`、`measurements/x4_160x160.json` | 128 像素有效块，每边另读 16 像素 |

尺寸后缀按高 × 宽排列。完整实验另编 128×128、144×144、192×192 三个方形输入和 192×256、240×320 两个整图输入。每个 OM 与本次编译输出的 JSON 成对使用，加载前比对摘要。不同安装环境、编译路径或工具版本生成的 OM 字节可能不同。

公开目录只保留这份说明。不要把下载的源文件、权重、探针张量、ONNX、OM 或编译缓存提交到仓库。
