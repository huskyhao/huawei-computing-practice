# 资料、模型与素材说明

## 模型与原始实现

- Ge 等的 [YOLOX 原始论文](https://arxiv.org/abs/2107.08430)介绍无锚框检测、解耦检测头和 SimOTA。本文采用已有权重进行推理，没有重新训练。
- [Megvii 官方 ONNX 模型表](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/demo/ONNXRuntime/README.md)与 [0.1.1rc0 发布页](https://github.com/Megvii-BaseDetection/YOLOX/releases/tag/0.1.1rc0)给出了 Nano、Tiny 两种 416 输入模型。[下载与校验程序](scripts/fetch.py)指定了两个 release 文件的地址和逐文件 SHA-256。上游[代码许可证](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/LICENSE)为 Apache-2.0。本项目只记录评测结果和获取步骤，不转发权重或 OM，也不据代码许可证推断其他场景的权重授权。
- [输入预处理](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/yolox/data/data_augment.py)、[输出网格与 NMS](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/yolox/utils/demo_utils.py)、[ONNX Runtime 示例](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/demo/ONNXRuntime/onnx_inference.py)用于核对通道顺序、补边、步长和置信度。实验按类别做连续坐标 NMS，框裁到原图边界，每图最多保留 100 个，统计值不与官方模型表直接对比。

## 实机工具链

- 华为 [CANN 8.0.0 Python 模型加载及推理](https://www.hiascend.com/document/detail/zh/canncommercial/800/developmentguide/appdevg/aclpythondevg/aclpythondevg_0032.html)与 [ATC 转换示例](https://www.hiascend.com/document/detail/zh/CANNCommunityEdition/800alpha001/devguide/moddevg/graphguide/atlasgraphug_24_0007.html)。后者用于核对 ONNX 框架编号与目标 SoC 参数。实测工具包版本和命令见 [Nano 转换记录](measurements/build_nano.json)与 [Tiny 转换记录](measurements/build_tiny.json)及 [环境](measurements/environment.json)。
- [ONNX Runtime 的线程配置](https://onnxruntime.ai/docs/performance/tune-performance/threading.html)用于核对 `intra_op_num_threads` 和线程池空转策略。

## 测试集与可公开样图

- Lin 等的 [Microsoft COCO 论文](https://arxiv.org/abs/1405.0312)、[COCO 下载清单](https://github.com/cocodataset/cocodataset.github.io/blob/master/dataset/download.htm)、[TensorFlow Datasets 校验和](https://github.com/tensorflow/datasets/blob/master/tensorflow_datasets/url_checksums/coco.txt)和 [COCOeval 评测实现](https://github.com/cocodataset/cocoapi/blob/master/PythonAPI/pycocotools/cocoeval.py)。下载使用同名公开 S3 桶的 HTTPS 地址。
- 按 [COCO 使用条款](https://github.com/cocodataset/cocodataset.github.io/blob/master/dataset/termsofuse.htm)，标注来自 COCO Consortium，使用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。`truth.csv` 为实例标注表的数值摘录，仅保留图片 ID、类别、边界框、标注面积和群体标志。未提供 COCO 原图。原图各自的许可不随标注授权改变。
- 两幅单独展示的原始样图均来自 [scikit-image 0.25.2 数据模块](https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/data/_fetchers.py)，对应 [数据说明](https://scikit-image.org/docs/0.25.x/api/skimage.data.html)。[Chelsea](samples/chelsea.png) 由 Stefan van der Walt 拍摄，[Coffee](samples/coffee.png) 由 Rachel Michetti 拍摄，致谢 Pikolo Espresso Bar，两者均为 [CC0](https://creativecommons.org/publicdomain/zero/1.0/)。随附 PNG 只保留必要块，像素经逐字节校验。博客图叠加了实机推理给出的框与分数，不计入 COCO 指标。
