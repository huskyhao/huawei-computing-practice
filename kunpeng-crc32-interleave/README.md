# 鲲鹏单核 CRC32 的逐包与交错处理

[社区博客](blog.md) · [配图](assets/crc32.png) · [通用组表格](measurements/formal/table.md) · [固定长度复验](measurements/fixed64/table.md) · [资料](sources.md) · [公开范围](PUBLICATION.md)

通用实现每轮测试 4 种包长和 5 条路径，共 11 轮、220 批。单独的 64 B 专用构建只测两条路径，另有 22 批。两次预实验单列，未计入正式结果。适用于重复读取四个独立、等长、已在内存中的数据包。

## 在普通电脑核对结果

Python 3.12 或 3.13 标准库即可，无需 AArch64 机器。

```bash
python scripts/analyze.py --check
python scripts/verify_artifacts.py
```

分析脚本按种子 314159 重建随机顺序，验证批次数与页位置，再按确定性算法生成输入，用 Python 的 zlib 复算保存的四个 CRC。它还核对反汇编中的指令和寄存器特征、正确性记录、墙钟与线程 CPU 时间统计、配对中位数及胜出次数。第二条命令额外检查文件清单、图片和分类标签。

绘图需要 Matplotlib 及中文字体。运行 `python scripts/make_figure.py` 会重新生成 `assets/crc32.png`。可设置环境变量 `CJK_FONT` 指向字体文件。不同渲染环境可能改变图片字节，建议先在副本中绘图，保留清单对应的原图。

## 在实机重跑

采用小端 AArch64 Linux、CRC 扩展、GCC 14.3.0（含 UBSan）、GNU binutils 2.44、Python 3.12、numactl 2.0.18、Bash、awk、sed 和常用 GNU 工具。需 CPU 4、节点 0、4 KiB 页及查询自身页面位置的权限。脚本只绑定新进程。其他编译器的代码生成可能与存档不同，若反汇编检查未通过，请先比较实际指令。

从实验目录执行。标签用于创建全新目录，若已存在会停止。

```bash
bash scripts/run.sh smoke_general pilot
bash scripts/run64.sh smoke_fixed pilot
python3 scripts/analyze.py --label smoke_general --pilot --write
python3 scripts/analyze.py --label smoke_fixed --pilot --fixed --write
bash scripts/run.sh try_general formal
bash scripts/run64.sh try_fixed formal
python3 scripts/analyze.py --label try_general --write
python3 scripts/analyze.py --label try_fixed --fixed --write
```

`--write` 只创建新的 `summary.json` 和 `table.md`，同一标签再次复核时改用 `--check`。输出保存在 `measurements/<标签>/`、`logs/` 和 `build/<标签>/`。新运行的日志可能含设备信息，转发请遵循 [公开范围](PUBLICATION.md)。

## 代码与证据

| 文件 | 用途 |
| --- | --- |
| [src/crc.c](src/crc.c) | 字节表、CRC32B、朴素 CRC32X、逐包展开和四包交错 |
| [src/specialize.c](src/specialize.c) | 引入同一套算法，在两条路径入口增加 64 B 分支，让编译器看到常量 |
| [src/bench.c](src/bench.c) | 参考校验、预热、计时、上下文切换、缺页及输入全页 NUMA 查询 |
| [scripts/plan.py](scripts/plan.py) | 生成每轮测量计划，固定版沿用选中配置在原轮次中的顺序和位置编号 |
| [measurements/formal](measurements/formal) 与 [measurements/fixed64](measurements/fixed64) | 正式原始计时、构建参数、反汇编、UBSan 检查、测量计划和重算结果 |
| [measurements/pilot](measurements/pilot) 与 [measurements/pilot64](measurements/pilot64) | 预实验，每种配置约 1 MiB 累计输入，只跑一轮 |
| [metadata.json](metadata.json) | 标题、分类和完整标签 |

`raw.csv` 中 `length` 是单包字节数，`reps` 是四包函数的调用次数，`slot` 为该轮原计划中的位置。`wall_ns` 和 `cpu_ns` 分别使用 `CLOCK_MONOTONIC_RAW` 和 `CLOCK_THREAD_CPUTIME_ID`。每批吞吐量等于 `4 × length × reps / wall_ns`，单位为 GB/s。计时前后各查询一次输入区所有页面，两个 `pages_*_node0` 字段记录通过检查的页数。`crc0` 到 `crc3` 是计时结束后最后一次调用的结果。

## 继续核对实验细节

### 不同包长下的五种实现

先用一张 256 项的表逐字节计算，再换成逐字节硬件指令 `CRC32B`，接着用朴素的八字节循环 `CRC32X`，最后比较前面两种每轮更新四次的实现。下表是通用函数在不同包长下的单核吞吐量中位数，单位为十进制 GB/s，越高越好。

| 每包长度 | 逐字节查表 | CRC32B | 朴素 CRC32X | 逐包四次展开 | 四包交错 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 64 B | 0.336 | 1.871 | 9.633 | 3.940 | 15.831 |
| 1500 B | 0.287 | 2.048 | 13.888 | 15.057 | 17.967 |
| 4 KiB | 0.288 | 2.066 | 15.689 | 20.538 | 19.984 |
| 64 KiB | 0.286 | 2.066 | 14.839 | 17.188 | 16.053 |

以 64 B 为例，交错版相对逐包四次展开的配对吞吐比是 **4.014**。换成朴素八字节循环作基准，比值就降到 **1.643**。逐包四次展开只跑出了朴素版的 **0.410 倍**。三个比值都是先在同一轮内相除，再取 11 轮的中位数，和表中两个中位数直接相除略有差别。

包长再大一点，情况又变了。1500 B 时交错版相对逐包展开为 1.190 倍，11 轮全胜。4 KiB 时为 0.976 倍，11 轮只赢 1 轮。64 KiB 时为 0.934 倍，一轮也没赢。选择实现时需要先知道业务的包长分布。

### 通用版与定长版的差异

| 64 B 复验 | 逐包展开 GB/s | 四包交错 GB/s | 交错 / 逐包的配对中位数 | 11 轮最小至最大 |
| --- | ---: | ---: | ---: | ---: |
| 通用函数 | 3.940 | 15.831 | 4.014 | 3.263–4.115 |
| 命中常量路径 | 20.102 | 19.292 | 0.960 | 0.944–0.969 |

### 反汇编节选

用 GNU objdump 查看实测二进制，抽出主循环中的四条更新指令，寄存器就能说明问题。

```asm
// 逐包展开                      // 四包交错
crc32x w3, w3, x8              // crc32x w7, w7, x11
crc32x w3, w3, x7              // crc32x w6, w6, x10
crc32x w3, w3, x6              // crc32x w4, w4, x9
crc32x w3, w3, x5              // crc32x w5, w5, x12
```

左边四次都读写 `w3`，右边分别更新四个寄存器。

### CRC 约定、验证和计时

这里用的是与 `zlib.crc32` 一致的 CRC-32。状态从 `0xffffffff` 开始，反射多项式为 `0xedb88320`，最后按位取反。字符串 `123456789` 应得到 `0xcbf43926`。Arm 的 `__crc32d` 一次消化 8 字节，结果仍为 32 位。多一个字母 c 的 `__crc32cd` 计算的是另一种多项式的 CRC-32C。

小端 AArch64 上，`load64` 用固定长度的 `memcpy` 把八字节复制进局部 `uint64_t`。1500 字节的包会让部分包头偏离 8 字节边界，这个写法避免了直接解引用未对齐的 `uint64_t *`。每包先处理完整八字节块，最后几个字节用 `__crc32b` 收尾。1500 B 恰好包含 187 个八字节块和 4 个尾字节。

每次运行先用逐位计算的参考实现检查五种函数，覆盖 8 种起始偏移、269 种长度，包括空包、非整块尾部和正式包长，另跑一遍 GCC 未定义行为检测。正式批次在预热后和计时后分别核对四个结果。离线分析再用 Python 重建输入，拿 `zlib.crc32` 核对全部 242 批最后一次调用保存的 968 个值。每批内部的每次重复没有逐次写日志。

### 计时环境与资源

机器是双路、96 核的 TaiShan-v110，运行 NixOS 26.05 和 Linux 6.12.111。编译用 GCC 14.3.0，主要参数为 `-O3 -march=armv8.2-a+crc -mtune=tsv110 -fno-lto`。计时驱动和校验函数分开编译，驱动通过函数指针重复调用。运行前检查 `HWCAP_CRC32`，进程固定在 CPU 4，内存绑定节点 0。正式批次前后共做了 484 次输入区域全页查询，涉及的页面都在节点 0。

通用组每轮将 4 种长度和 5 种实现打乱，11 轮共 220 批。常量组沿用同轮两个对应配置的先后顺序，另有 22 批。每批先预热 16 次，再将 `32 MiB / (4 × 每包长度)` 向下取整作为重复次数。实际累计字节数除以墙钟纳秒，数值就是 GB/s。计时包括调用、读取、计算和写出四个结果，排除生成输入、建表与校验。

每批重复使用同一组四个包，最大的工作集只有 256 KiB。**图里的 20 GB/s 是热数据校验吞吐**，不代表网卡收包速率或持续读主存的带宽。服务器有其他负载，正式计时合计记录到 67 次非自愿上下文切换、零次缺页，全部数据保留。用线程 CPU 时间重算，64 B 的两个配对比值分别为 4.008 和 0.957，结论一致。
