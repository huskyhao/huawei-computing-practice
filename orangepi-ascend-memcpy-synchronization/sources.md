# 来源与核查范围

全部复制计时与逐窗口字节验证来自本目录新实机运行，未复用之前的推理或 Stream 实验数据。

- [CANN 8.0.0：数据传输调用流程](https://www.hiascend.com/doc_center/source/en/canncommercial/800/appdevg/aclpythondevg/aclpythondevg_0011.html)：同步与异步接口、运行模式和数据传输方向。
- [CANN 8.0.0：memcpy_async](https://www.hiascend.com/doc_center/source/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0125.html)：源与目标地址需要 64 字节对齐，提交成功后仍需同步确认完成。
- [CANN 8.0.0：synchronize_stream](https://www.hiascend.com/document/detail/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0090.html)：阻塞至指定 Stream 任务完成；网页路由标题可能较新，接口正文及实机调用共同核对。

只测 ACL_DEVICE 形态的热缓冲区重复 D2D 复制，不测 Host 上传、计算重叠或物理总线带宽。没有硬件 trace，不把循环与等待时间精确归因于某个 DMA/驱动机制。外部链接集中在此，正文保留必要的系列 GitHub 链接。
