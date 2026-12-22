# 资料、权重与样本说明

## 识别模型

- [PaddleOCR 的中文 PP-OCRv4 识别配置](https://github.com/PaddlePaddle/PaddleOCR/blob/release/2.7/configs/rec/PP-OCRv4/ch_PP-OCRv4_rec.yml)给出 PPLCNetV3、SVTR、CTC 分支、空格选项和评估尺寸。训练还包含辅助头。部署接口以下载图和两个 OM 的实际描述为准。
- [PaddlePaddle 的 PP-OCRv4_mobile_rec 模型卡](https://huggingface.co/PaddlePaddle/PP-OCRv4_mobile_rec)说明任务、使用方法与 Apache-2.0 许可。板上使用下列 RapidOCR 分发的 ONNX，未把原始 Paddle 权重当作测试输入。
- [RapidOCR v3.7.0 注册表](https://github.com/RapidAI/RapidOCR/blob/v3.7.0/python/rapidocr/default_models.yaml)的 ONNX 识别项对应 [ModelScope 文件](https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.7.0/onnx/PP-OCRv4/rec/ch_PP-OCRv4_rec_infer.onnx)。SHA-256 为 `48fc40f24f6d2a207a2b1091d3437eb3cc3eb6b676dc3ef9c37384005483683b`。另见 [RapidOCR 模型许可清单](https://github.com/RapidAI/RapidOCR/blob/main/python/MODEL_LICENSES.md)。合集不分发权重、完整字典或 OM。
- [PP-OCRv3 论文](https://arxiv.org/abs/2206.03001)介绍轻量 SVTR_LCNet 的技术沿革。版本 4 的具体结构以第一项配置为准。[Graves 等的 CTC 论文](https://www.cs.toronto.edu/~graves/icml_2006.pdf)说明路径、空白标签和折叠规则。代码使用逐步最大值构成的贪心路径。

## 推理与测量

- [CANN 8.0.0 ATC 工具指南](https://www.hiascend.com/doc_center/source/zh/canncommercial/800/devaids/devtools/atc/CANN%E5%95%86%E7%94%A8%E7%89%88%208.0.0%20ATC%E5%B7%A5%E5%85%B7%E6%8C%87%E5%8D%97%2001.pdf)用于核对 ONNX 框架编号、芯片目标及静态输入形状。
- [CANN 8.0.0 的 pyACL 模型执行流程](https://www.hiascend.com/document/detail/zh/canncommercial/800/developmentguide/appdevg/aclpythondevg/aclpythondevg_0032.html)说明描述符、内存、Dataset、同步执行和资源释放。实测集成设备运行模式为 0，代码先检查模式再使用设备内复制。
- [ONNX Runtime 线程管理](https://onnxruntime.ai/docs/performance/tune-performance/threading.html)用于核对算子内线程数、顺序图执行和工作线程自旋配置。进程实际可用的 CPU 由系统亲和性读取。

## 图片与字体

24 句虚构业务文本和三个渲染版本由本项目 [corpus.py](scripts/corpus.py) 生成，未使用客户照片或第三方票据。字体为 [Noto Sans CJK SC Regular，Sans2.004](https://github.com/notofonts/noto-cjk/blob/Sans2.004/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf)，按 [SIL Open Font License 1.1](https://github.com/notofonts/noto-cjk/blob/Sans2.004/LICENSE) 使用。字体文件需自行获取，公开包仅含渲染后的 PNG 和字节摘要。
