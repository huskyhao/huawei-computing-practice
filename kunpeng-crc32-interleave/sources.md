# 资料与实测证据

## 指令与校验约定

- [Arm C Language Extensions · CRC32 intrinsics](https://arm-software.github.io/acle/main/acle.html#crc32-intrinsics) 列出头文件、特性宏、不同宽度的 CRC-32 和 CRC-32C 函数签名。本文所用 `__crc32d` 接收 64 位数据与 32 位状态。实际机器指令见反汇编。
- [RFC 1952 §8 · Sample CRC Code](https://www.rfc-editor.org/rfc/rfc1952.html#section-8) 提供 256 项字节表、反射多项式 `0xedb88320` 以及处理前后取反的参考算法。
- [RFC 3720 · CRC32C](https://www.rfc-editor.org/rfc/rfc3720.html#page-189) 给出 CRC32C 的生成多项式，含最高次项为 `0x11edc6f41`。两类校验不可替换。
- [Python 标准库 · zlib.crc32](https://docs.python.org/3/library/zlib.html#zlib.crc32) 说明默认 API 初始参数以及无符号 32 位结果。分析程序重建输入后直接调用此 API 作为独立对照。
- [zlib 1.3.1 · crc32.c](https://github.com/madler/zlib/blob/v1.3.1/crc32.c#L553-L615) 提供单消息分段计算、按长度合并和尾部处理的具体例子。这里保留四个独立结果，未对 zlib 的性能进行基准测试。

## 系统接口与本机证据

- [Linux 内核文档 · ARM64 ELF hwcaps](https://docs.kernel.org/arch/arm64/elf_hwcaps.html) 用于核实 `getauxval(AT_HWCAP)` 和 `HWCAP_CRC32`。
- [Linux man-pages · move_pages(2)](https://man7.org/linux/man-pages/man2/move_pages.2.html) 说明 `pid=0` 及 `nodes=NULL` 的含义。本实验仅查询当前进程输入页的 NUMA 节点。
- 通用构建的 [逐包版](measurements/formal/serial4.asm) 和 [交错版](measurements/formal/interleave4.asm)，固定长度构建的 [逐包版](measurements/fixed64/serial4.asm) 和 [交错版](measurements/fixed64/interleave4.asm) 来自各自实测二进制。反汇编对应 GCC 14.3.0、GNU binutils 2.44 和项目内记录的构建选项。
- 所有速度与胜负统计来自 [通用组原始计时](measurements/formal/raw.csv) 和 [64 B 专用组原始计时](measurements/fixed64/raw.csv)。资料只用于核对接口与算法，不提供本机性能预测。
