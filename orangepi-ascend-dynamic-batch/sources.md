# 资料和适用范围

本文的档位、控制缓冲区大小、模型文件大小、各路径时延和正确性来自本项目的板端记录。以下资料用于核对接口约定和模型语义。

- 昇腾 CANN 商用版 8.0.0 的 [ATC 动态 batch 选项](https://www.hiascend.com/document/detail/en/canncommercial/800/devaids/atc/atlasatcparam_16_0018.html)与[《ATC 工具指南》§7.2.2.5–6](https://www.hiascend.com/doc_center/source/zh/canncommercial/800/devaids/devtools/atc/CANN%E5%95%86%E7%94%A8%E7%89%88%208.0.0%20ATC%E5%B7%A5%E5%85%B7%E6%8C%87%E5%8D%97%2001.pdf#page=114)说明如何声明离散档位、使用首维 -1 以及新增控制输入。动态和静态编译产物可能不同。
- 同版 [Python 动态模型推理流程](https://www.hiascend.com/document/detail/en/canncommercial/800/appdevg/aclpythondevg/aclpythondevg_0046.html)、[get_dynamic_batch](https://www.hiascend.com/doc_center/source/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0221.html) 和 [set_dynamic_batch_size](https://www.hiascend.com/doc_center/source/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0160.html)用于核对可选档位、控制项名称、输入 Dataset 和执行前的调用顺序。
- 同版 [get_output_size_by_index](https://www.hiascend.com/doc_center/source/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0209.html)、[get_cur_output_dims](https://www.hiascend.com/doc_center/source/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0223.html)区分最大档输出容量与选档后的实际形状。只截取前若干有效行取决于这里的连续行布局与逐行独立模型。
- 同版 [acl.mdl.execute](https://www.hiascend.com/doc_center/source/zh/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0145.html)说明同步执行及同一 Context 的要求。
- ONNX [MatMul 13](https://onnx.ai/onnx/operators/onnx__MatMul.html#matmul-13) 和 [Relu 13](https://onnx.ai/onnx/operators/onnx__Relu.html#relu-13) 给出本模型所用矩阵乘法和逐元素非线性的定义。项目固定 opset 13，板上使用 ONNX 1.16.2。
