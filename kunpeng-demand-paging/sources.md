# 官方来源与核查范围

1. [Linux man-pages：mmap](https://man7.org/linux/man-pages/man2/mmap.2.html)。核查匿名、私有映射与初始零内容；映射成功不提供全部可写页已预填充的性能保证。
2. [Linux man-pages：madvise](https://man7.org/linux/man-pages/man2/madvise.2.html)。核查 MADV_NOHUGEPAGE、MADV_POPULATE_WRITE 的成功语义及它与显式逐页写入的联系；同时核查可读预填充可能映射 shared zeropage 的背景。没有把预填充描述成免费的操作。
3. [Linux 内核：The /proc Filesystem](https://www.kernel.org/doc/html/latest/filesystems/proc.html)，1.1 中 smaps 部分。核查精确映射的 RSS、页大小和 AnonHugePages 等字段，未把 KernelPageSize 单独当成没有大页的充分证明。
4. [Linux man-pages：getrusage](https://man7.org/linux/man-pages/man2/getrusage.2.html)。核查 RUSAGE_THREAD、小缺页、大缺页及上下文切换语义。缺页计数与阶段耗时来自实际 CSV。
5. [Linux 内核：NUMA Memory Policy](https://www.kernel.org/doc/html/latest/admin-guide/mm/numa_memory_policy.html)。核查进程继承的内存策略与分配节点控制；最终物理页位置另以自身页面查询验证。

官网当前内核文档可能包含实机较新接口，本文只使用 Linux 6.12.111 实际验证的功能。RSS/缺页现象与共享零页的联系是机制解释，未采集 PFN、硬件 PMU 或磁盘 I/O trace。性能结论仅来自本项目受控实测。
