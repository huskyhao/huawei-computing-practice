# 资料与核查范围

性能数据全部来自本目录的新实机运行，未复用旧计时；固定模型与测试输入沿用系列实验，通过哈希核对。

- [NumPy 1.24：ndarray.tobytes](https://numpy.org/doc/1.24/reference/generated/numpy.ndarray.tobytes.html)：按指定顺序生成 bytes 副本。
- [NumPy：ascontiguousarray](https://numpy.org/doc/stable/reference/generated/numpy.ascontiguousarray.html)：返回 C 连续数组，原输入已连续时可返回原对象。
- [NumPy：ndarray.ctypes](https://numpy.org/doc/stable/reference/generated/numpy.ndarray.ctypes.html)：地址、strides 与所有权/生命周期是不同约束。
- [华为官方：数据传输调用流程](https://www.hiascend.com/doc_center/source/zh/canncommercial/850/appdevg/acldevg/aclpythondevg_0011.html)：同步复制与运行形态区别。在线指南为 8.5 路径，实测兼容性以 CANN 8.0.0 的模式、返回码及输出检查为准。
- [CANN 8.0.0：execute](https://www.hiascend.com/doc_center/source/zh/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0145.html)：本合集既有模型实验使用的同步执行接口索引。

stable 文档可能较实测 NumPy 1.24 新，数组 strides、连续性与四种路径均在实际版本验证。未采集硬件 trace，不把阶段变化归因为特定缓存或设备调度机制。
