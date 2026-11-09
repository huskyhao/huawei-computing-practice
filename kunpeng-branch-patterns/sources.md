# 原始与官方来源

1. [GCC 14.3.0 Optimize Options](https://gcc.gnu.org/onlinedocs/gcc-14.3.0/gcc/Optimize-Options.html)：核查 if-conversion 可把条件跳转改成无分支等价形式，以及循环/SLP 向量化与相关禁用选项。实际输出另由 kernels.s 核实。
2. [Arm Instruction Set Reference Guide](https://documentation-service.arm.com/static/6245c734b059dc5ff9a8bdab)，D2.183 UMADDL：核查两个 32 位无符号乘数与 64 位加数的运算语义；不从指令手册推导实机吞吐或延迟。
3. [Arm：Condition Codes 2: Conditional Execution](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/condition-codes-2-conditional-execution)：仅作为预测分支与条件执行之间存在成本权衡的背景。该文主要讨论 ARM/Thumb 指令形式，不是 TaiShan-v110 微架构说明，未借用其数值或指令示例。
4. [Linux man-pages：clock_gettime](https://man7.org/linux/man-pages/man3/clock_gettime.3.html)：核查单调原始时钟与线程 CPU 时钟的计时含义。

性能数字全部来自本项目 CSV。关于预测困难的原因分析是受控排列和汇编证据支持的解释，没有 PMU 事件计数，不宣称测得具体误预测率或处理器内部设计。正文不嵌这些外部超链接。
