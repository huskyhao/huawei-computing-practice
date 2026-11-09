# 资料与核查范围

性能数字、汇编、页面位置和调度计数来自本目录的新实机运行。

- [Arm：指针追逐与缓存/内存延迟](https://learn.arm.com/learning-paths/servers-and-cloud-computing/memory-subsystem/pointer-chase-latency/)：单条地址依赖限制内存级并行，独立读取可重叠等待；不提供本次设备性能数据。
- [Kiriansky 等：Cimple: Instruction and Memory Level Parallelism](https://arxiv.org/abs/1807.01624)：原始论文讨论单线程交错推进独立工作。此实验没有实现 Cimple，也未搬用论文加速比。
- [GCC：优化选项](https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html)：编译参数官方索引，实际参数与汇编已保存。

ns/load 是完成读取的摊销成本，多链时不等于一次内存请求延迟。未采集 PMU/trace，不能倒推硬件请求槽数量，也没有测量物理总线带宽。页面查询只读本进程页面位置，未改系统配置。
