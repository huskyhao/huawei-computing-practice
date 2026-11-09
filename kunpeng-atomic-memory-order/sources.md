# 来源与核查范围

性能记录、精确计数与生成汇编来自本目录的新实机运行；固定 LSE 和单个共享地址，只改变内存序与竞争线程数。

- [GCC 14.3：内存模型感知原子内建](https://gcc.gnu.org/onlinedocs/gcc-14.3.0/gcc/_005f_005fatomic-Builtins.html)：内存序概要、原子性前提，以及运行时内存序可能映射为 seq_cst 的实现说明。
- [GCC：AArch64 选项](https://gcc.gnu.org/onlinedocs/gcc/AArch64-Options.html)：目标架构、LSE 和 outline atomics 的选项索引，真实参数另行保存。

内存序概要不能代替完整语言模型推理。没有测试消息发布、锁或跨多个原子对象的算法；未用含数据竞争的程序做性能对照。相同 RMW 指令形态不表示源语言语义相同，观察到的吞吐也不是逐条指令延迟或硬件队列容量。
