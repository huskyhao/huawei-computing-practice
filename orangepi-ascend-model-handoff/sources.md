# 参考资料与核对范围

## CANN 8.0.0 与 pyACL

- [模型执行指南](https://www.hiascend.com/doc_center/source/zh/canncommercial/800/developmentguide/appdevg/aclpythondevg/aclpythondevg_0032.html)说明模型描述、数据集、输入输出和执行的关系。程序加载实际 OM 后查询接口属性。
- [acl.create_data_buffer](https://www.hiascend.com/doc_center/source/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0016.html)说明使用地址和大小创建数据缓冲区描述。底层内存与描述对象分开管理。本实验以独立描述引用同一段内存，并用地址核对和实际输出验证该组合。
- [acl.mdl.execute](https://www.hiascend.com/doc_center/source/zh/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0145.html)给出同步模型执行及上下文要求。本文用同一个上下文顺序调用两个模型。
- [acl.rt.memcpy](https://www.hiascend.com/doc_center/source/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0124.html)列出目标容量、复制字节数、方向参数及同步限制。前段完成依靠同步执行返回，实验没有通过拷贝接口等待其他流，也没有据传入的方向参数推断实际总线路径。
- [acl.util.ptr_to_bytes](https://www.hiascend.com/doc_center/source/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0056.html)和 [acl.util.bytes_to_ptr](https://www.hiascend.com/doc_center/source/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0055.html)分别用于从地址读取字节串和取得字节串地址。中转代码持有临时对象，直至写入后段缓冲区的同步拷贝返回。

## 数值模型

使用 ONNX 规范中的 [MatMul-13](https://onnx.ai/onnx/operators/onnx__MatMul.html#matmul-13) 和 [Relu-13](https://onnx.ai/onnx/operators/onnx__Relu.html#relu-13)。图、权重和输入由脚本生成，未使用外部模型或数据集。

## 结论边界

上述资料用于核对算子语义和接口约束。两份特定 OM 共享地址的可行性来自设备验证。所有时延均来自配套 CSV。没有对 CANN 内部数据搬运、编译器融合、显存节省量或异步提交做推断。
