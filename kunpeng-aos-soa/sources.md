# 资料与实测证据

1. [Intel, Memory Layout Transformations](https://www.intel.com/content/www/us/en/developer/articles/technical/memory-layout-transformations.html) 介绍把同一条记录的字段放在一起和把同类字段放在一起的区别，以及跨字段局部性与连续访问之间的取舍。本文只借用布局定义与访问方式，全部性能数据来自本机。
2. [GCC 14.3.0, Optimize Options](https://gcc.gnu.org/onlinedocs/gcc-14.3.0/gcc/Optimize-Options.html) 说明 `-ftree-loop-vectorize` 与 `-ftree-slp-vectorize` 分别控制循环和基本块向量化。是否实际生成向量指令还须查看优化报告和目标代码。
3. [Arm Neon Intrinsics Reference](https://arm-software.github.io/acle/neon_intrinsics/advsimd.html) 中的 `vaddw_u32`、`vaddw_high_u32` 对应 `UADDW`、`UADDW2`，用于解释将无符号 32 位元素扩展到 64 位后累加的指令。测试代码只写 C 循环，未手工调用内在函数。
4. [Linux 内核 ABI · CPU 缓存属性](https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-devices-system-cpu) 说明 `level`、`type`、`size`、`coherency_line_size` 和 `shared_cpu_list`。本机按同一顺序保存 [CPU 4 的缓存信息](measurements/formal/cache.csv)。
5. [Linux man-pages · move_pages(2)](https://man7.org/linux/man-pages/man2/move_pages.2.html) 说明将 `nodes` 设为 `NULL` 可查询当前页面所在的 NUMA 节点，实验使用 `pid=0` 查询自身内存。
6. [Linux man-pages · clock_gettime(3)](https://man7.org/linux/man-pages/man3/clock_gettime.3.html) 用于区分单调时钟与线程 CPU 时间，原始记录分别保留两者。

主实验的 [GCC 优化报告](measurements/formal/vectorization.txt)、[关闭向量化的反汇编](measurements/formal/scalar.asm)、[允许向量化的反汇编](measurements/formal/auto.asm) 和 [遍历顺序对照反汇编](measurements/order/auto.asm) 来自实际构建。性能统计只使用 [主实验 CSV](measurements/formal/raw.csv) 和 [遍历顺序对照 CSV](measurements/order/raw.csv)。
