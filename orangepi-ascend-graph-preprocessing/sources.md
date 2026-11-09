# 官方来源及核查范围

1. [ONNX Cast，版本 13](https://onnx.ai/onnx/operators/onnx__Cast.html#cast-13)：核查 to 指定输出类型及形状保持。本文使用 uint8 → float32，不借用较新 opset 的低位宽或 float8 功能。
2. [ONNX Mul，版本 13](https://onnx.ai/onnx/operators/onnx__Mul.html#mul-13)：核查同类型逐元素乘法与标量广播；本图 Cast 后才与 float32 标量相乘。
3. [CANN 8.0.0 ATC 工具指南](https://www.hiascend.com/doc_center/source/zh/canncommercial/800/devaids/devtools/atc/CANN%E5%95%86%E7%94%A8%E7%89%88%208.0.0%20ATC%E5%B7%A5%E5%85%B7%E6%8C%87%E5%8D%97%2001.pdf)：核查 framework、input_format、input_shape、soc_version 与 precision_mode 参数。本项目实际目标与参数由 compile.json、运行版本和私有命令日志核实，不将编译策略名字当作逐算子实现证明。

实际安装 ONNX 为 1.16.2，模型 opset 固定为 13；官网页面会展示其他版本，引用限定上述版本章节。所有性能与数值结论来自本项目原始输出，未从文档借用性能数字。正文无外部文档超链接。
