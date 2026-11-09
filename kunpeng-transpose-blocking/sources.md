# 来源与核查范围

本目录全部耗时、页面检查、正确性验证及汇编来自新的鲲鹏实机运行。

- [Intel 官方：循环互换与缓存分块](https://www.intel.com/content/www/us/en/docs/advisor/cookbook/2024-2/optimize-memory-access-patterns.html)：讨论访问顺序和分块如何改变局部性。其案例为另一平台的矩阵乘法，仅用于方法原理，不搬用其性能数字，也不把其架构结论套用于本次转置。
- [Linux man-pages：clock_gettime](https://man7.org/linux/man-pages/man3/clock_gettime.3.html)：CLOCK_MONOTONIC_RAW 与 CLOCK_THREAD_CPUTIME_ID 的语义；线程 CPU 时间不含脱离调度的间隔，但不能排除执行期间资源竞争。
- [GCC 官方：优化选项](https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html)：编译选项索引。真实参数、标量内核汇编和源代码身份另行保存。

没有 PMU 或硬件 trace，不能由转置耗时确定具体缓存缺失次数。仅测三个二次幂维度、紧凑行距、32 位整数和标量实现，不声称 tile16 对所有尺寸或架构最优。
