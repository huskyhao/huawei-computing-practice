# 来源与核查范围

模型源图、权重和输入身份逐项核对；编译、推理计时与输出误差来自本目录新运行。

- [CANN 8.0.0 ATC 工具指南](https://www.hiascend.com/doc_center/source/zh/canncommercial/800/devaids/devtools/atc/CANN%E5%95%86%E7%94%A8%E7%89%88%208.0.0%20ATC%E5%B7%A5%E5%85%B7%E6%8C%87%E5%8D%97%2001.pdf)：第 7.3.3.1 节（正文页 164 起）描述 precision_mode，force_fp32/cube_fp16in_fp32out 的关系及按算子支持选择的策略。
- [同系列模型生成源码](https://github.com/huskyhao/huawei-computing-practice)：系列输入模型生成来源保存在既有 ONNX→OM 项目；本目录另以 NumPy FP32 重算，误差参考不来自参数名或旧计时。

没有逐算子精度 dump 或硬件 trace，不由参数名、边界 dtype 或总耗时断言全部内部计算格式或实际后端。比较的是固定测试集上的数值误差、分类指标与完成成本，不推广为所有模型的精度/性能排序。
