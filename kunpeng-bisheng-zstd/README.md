# 鲲鹏服务器横向对比毕昇和 GCC 编译 Zstandard

在同一台双路 TaiShan-v110 上，用两套编译器从未修改的 Zstandard v1.5.7 源码构建静态库与多线程 CLI，测试实际的源码包和目标文件包。

[实验报告](blog.md) · [全部数表](results/tables.md) · [机器可读的统计结果](results/summary.json) · [版本与来源](sources.md) · [实测配置](measurements/platform.json) · [文件校验清单](manifest-sha256.txt)

| 任务 | 这一环境中的观测 |
| --- | --- |
| 全量编译 `-O3 -j8` | GCC 19.075 s，毕昇 9.759 s，毕昇用时减少 48.84% |
| 单核压缩源码 `-O3` | 一次性输入内存时，毕昇吞吐高 3.10%。默认 CLI 写文件时低 7.10% |
| 并行归档 `-O3 -T8` | 源码、目标文件两组中，毕昇的文件吞吐分别高 3.85%、4.98% |
| 从同一帧恢复文件 `-O3` | GCC 在两组均较快。毕昇的文件吞吐分别低 10.85%、10.08% |

上述百分比使用同一行条件下的 GCC 中位数作分母。`-O3` 是编译优化等级，`-3` 是另一个独立的压缩级别。所有恢复吞吐按还原后的未压缩字节数计算。

![两种编译器的全量构建耗时](assets/build.png)

## 先在普通电脑上离线复核

在本项目目录下运行。Python 3.11 及以上可用，数值验证只需标准库。使用没有关闭断言的解释器。验证不需要服务器、编译器或原始 tar。最后两条分别核对跨路径构建和运行先后次序的复测。

```bash
python -X utf8 -B scripts/verify.py
python -X utf8 -B scripts/analysis.py
python -X utf8 -B scripts/tables.py
python -X utf8 -B scripts/codegen.py
python -X utf8 -B scripts/relocate.py
python -X utf8 -B scripts/sequence.py verify
```

第一条命令会检查发布文件 SHA-256、Markdown 相对链接、构建身份、原始记录覆盖、随机顺序和配对关系、还原摘要、测试及退出状态，随后重算统计量并比对文章中的主要表格。其余命令可分别核验数值、完整表格和反汇编记录。它们能核对已有证据的一致性，重新执行工作负载需要下文的实机步骤。

重绘使用单独的分析环境，实测为 Python 3.13.5。Windows 自动选用微软雅黑，Linux 可用 Noto Sans CJK，亦可将 `CJK_FONT` 指向本机中文 TTF 或 TTC。字体与渲染器会影响 PNG 字节。

```bash
python -m pip install -r requirements-analysis.txt
python -X utf8 -B scripts/analysis.py --out ../zstd-analysis
python -X utf8 -B scripts/tables.py --out ../zstd-analysis/tables.md
python -X utf8 -B scripts/plot.py --out ../zstd-analysis/figures
```

## 复跑条件

- 实机使用 NixOS 26.05、Linux 6.12.111、AArch64、glibc 2.40、binutils 2.44、GNU Make 4.4.1、GCC 14.3.0 和 Python 3.12.10。需要 Bash，GNU tar、gzip、xz、curl、rpm、rpm2cpio、cpio、patchelf、diff、cmp、coreutils、Perl、numactl 以及 glibc 和内核开发头文件。过程不需要 root。预留约 15 GiB 工作空间，网络仅用于获取固定输入。
- [env.sh](scripts/env.sh) 选择已有 Nix 工具，打印出的 `GCC` 为原始编译器，`CORPUS_CC` 为构建 CPython 和编译计时辅助程序使用的包装器。若有多份同版 GCC，可在加载脚本前指定 `CORPUS_CC` 的绝对路径。工具链不全时请在隔离用户环境中准备对应版本。其他发行版需按本机的 glibc、启动文件和库目录核验脚本，未在其他系统给出同等结果保证。
- [config.py](scripts/config.py) 固定每轮 2 种编译器、2 个优化等级与随机种子。CPU 4–22 必须属于同一个允许绑定的节点 0。检查 `lscpu -e=CPU,CORE,SOCKET,NODE`、`numactl --hardware`、`taskset -pc $$`、`uptime`、`free -h` 和 `df -h .`。计时依赖 Linux 的 pidfd 和 wait4。这里的绑核只约束实验进程，不独占核心。若需改变 CPU 编号，请同时调整构建、检查、运行和离线断言并单独报告。
- 所有写入放在本轮新目录下，路径采用不含空白的普通目录名。已有计时数据和归档不会被脚本覆盖。编号为 `pilot` 的试跑、正式测试和补充诊断分开保存。整轮会进行多次真实编译和文件读写，宜先看共享负载。

## 1. 获取与核验工具链

从当前公开子目录复制脚本到新目录。后续命令均以该目录为工作目录，在同一个 Bash 会话中执行。

```bash
mkdir ../zstd-run
cp -R scripts ../zstd-run/
cd ../zstd-run
umask 077
bash scripts/fetch.sh
source scripts/env.sh
bash scripts/identity.sh
printf '%s\n' "$GCC" "$BISHENG" "$LOADER"
"$BISHENG" -v
"$GCC" -dumpmachine
```

[fetch.sh](scripts/fetch.sh) 校验仓库 primary 索引、AArch64 RPM、Zstandard 和 CPython 发布包，不运行 RPM 安装脚本。摘要及许可说明在 [sources.md](sources.md)。毕昇为通用 CPU 版，核对的版本串是 `BiSheng Enterprise 4.2.0.B009 clang version 17.0.6 (958fd14d28f0)`。仅看到普通 Clang 名称不能通过检查。

原包的 ELF 解释器路径在 NixOS 上无法直接完成编译。直接运行一次动态加载器还会遇到 `-cc1: error while loading shared libraries`。[identity.sh](scripts/identity.sh) 先读 ELF，再给项目内的驱动副本写入本机解释器与 RPATH，不改系统。用两种编译器各自生成并执行最小 AArch64 程序，记录前端、汇编器和动态依赖。两侧共享同一个用 GCC 编译的 [内存测量驱动](scripts/driver.c) 目标文件。测试驱动本身不作为编译器性能差异的自变量。

## 2. 固定输入并构建

```bash
nice -n 10 bash scripts/corpus.sh
python3 -B scripts/build.py pilot
python3 -B scripts/check.py pilot
python3 -B scripts/bench.py pilot try_runtime
python3 -B scripts/build.py build
python3 -B scripts/check.py build
python3 -B scripts/evidence.py
python3 -B scripts/archives.py --save
python3 -B scripts/archives.py
```

[生成脚本](scripts/corpus.sh) 在新目录中构建一次 CPython 3.13.5，保存带调试信息的 183 个目标文件。打包脚本核对 AArch64 ELF 类型，依据发行包内的普通文件清单逐个校验源码。GNU tar 格式，按相对路径排序，文件模式 0644，时间、UID 和 GID 为 0，属主名置空。

| 归档 | 文件数 | tar 字节 | tar MiB | 固定解压流字节 |
| --- | --- | --- | --- | --- |
| 源码 | 4,808 | 109,895,680 | 104.80 | 29,041,005 |
| 目标文件 | 183 | 63,252,480 | 60.32 | 16,323,306 |

- [source.jsonl](measurements/source.jsonl) 和 [objects.jsonl](measurements/objects.jsonl) 每行分别为相对路径、字节数与 SHA-256。[corpus.json](measurements/corpus.json) 记录 tar 及清单的 SHA-256。所有编译器和运行条件共享同一份输入。二进制输入会受本机编译器、头文件与调试路径影响，在其他环境重建时应冻结并报告自己的摘要。
- 首次归档按构建后的文件树收集源码，发现其中有 13 个额外的 `.pyc`，共 234,933 字节。保留旧记录但整批排除。改为按原始发行包取 4,808 个文件，逐个校验所有原文件未变，保留同一份目标文件归档和已验证的编译产物。重新执行试跑、自测、交叉校验和两类输入的整个运行矩阵。公开运行记录只对应修正后的输入。
- [archives.py](scripts/archives.py) 对照原包复查 637 个 Zstandard 文件、41 个编译单元、全部源码和两个 tar 中的每份内容。已有 [核验结果](measurements/archives.json)。`--portable` 可在仅保留发布源码包、primary 元数据、输入归档和清单的分析机上跳过 RPM 和解包树。
- [zstd.mk](scripts/zstd.mk) 固定所有 C 文件、库和链接顺序。正式构建每轮随机排列八个组合，重复五轮，无增量复用。计时仅到新 CLI 和对应静态库生成。第 1 轮 `-j8` 的四套可运行程序在 `private/build/{gcc2,gcc3,bs2,bs3}`。每个目录内有 `zstd`、`mem`、`libzstd.a` 和两个测试程序。[身份记录](measurements/identity.json) 保留实际编译、构建和链接命令，仅把机器路径换成了环境变量。`-###` 复查实际前端参数，`readelf`、`nm`、`ar t` 和文件摘要核对链接对象。
- 查看 [上游抽测与交叉解压](measurements/check_build.json)。每套程序执行有限次数的 `fuzzer` 和 `zstreamtest`，保留跳过的长测选项。每份流均做 `-t`，再由另一个编译器的同优化等级程序还原并 `cmp`。每类输入的解压使用同一份 `gcc3` 单线程输出。测试不要求不同调用方式产生相同的编码字节。

### 换目录后能否复现同一批文件

在这台服务器的另一个空目录重新解包、构建、抽测并完成 72 组试跑。两份 tar、全部逐文件清单、四个静态库和四个内存测试程序的摘要均与正式批次相同。四个 CLI 的摘要却都变了。查看二进制中的字符串，发现 `fileio.c`、`fileio_asyncio.c`、`util.c` 三个文件带有绝对源码路径。

补充对照保留新目录生成的静态库，仅给 11 个命令行编译单元增加 `-fmacro-prefix-map=新源码目录=原源码目录` 并重新链接。四个 CLI 的 SHA-256 都与正式程序吻合。该选项只用于定位复现差异，未用于性能测试。[记录](measurements/relocation.json) 仅保留相对文件名和摘要。

如需复做这一检查，先保留跑完上一步的 `zstd-run`。在同级的另一个新目录重复第 1 步及第 2 步中的前四行，加载新目录的环境后执行下列命令，指向第一次实验的源码和测量目录。

```bash
python3 -B scripts/relocate.py --original-src ../zstd-run/downloads/zstd-1.5.7 --reference ../zstd-run/measurements
```

## 3. 实际打包和还原

```bash
python3 -B scripts/demo.py
numactl --physcpubind=4-14 --membind=0 nice -n 10 \
  bash scripts/roundtrip.sh downloads/zstd-1.5.7 private/demo
```

[demo.py](scripts/demo.py) 实际调用 [roundtrip.sh](scripts/roundtrip.sh)，保存独立的 `private/roundtrip` 和 [验证记录](measurements/roundtrip.json)。第二条为可改路径的直接用法。将第一个参数换成本机可信目录、第二个换成未创建且不在输入下的输出目录。脚本默认用 `bs3` 编码、`gcc3` 解码，支持通过 `ENCODER`、`DECODER` 指定其他构建。检查压缩帧、tar 和展开后的完整文件树。若只需要对一个已有 tar 操作，可在没有同名输出的目录里执行以下等价步骤。

```bash
private/build/bs3/zstd -q -3 -T8 -B1M corpus/source.tar -o private/src.tar.zst
private/build/gcc3/zstd -qt --single-thread private/src.tar.zst
private/build/gcc3/zstd -qd --single-thread private/src.tar.zst -o private/restore.tar
cmp corpus/source.tar private/restore.tar
```

## 4. 主运行测试

```bash
python3 -B scripts/bench.py build runtime
```

[构建逐次数据](measurements/clean_build.jsonl) 与 [运行逐次数据](measurements/runtime.jsonl) 分开保存。后者 864 行，`warm=true` 的 72 行排除，正式 792 行。两套程序每轮每条件相邻运行，按种子随机交换前后，不按速度删除慢样本。

| 路径 | 计时范围 | 数据检查 |
| --- | --- | --- |
| 内存 | 预加载、分配、预热后计一次库调用。墙钟为 MONOTONIC_RAW，CPU 为进程 CPU 时钟 | 编码后在计时外解压，逐字节匹配。解码用固定帧与预分配缓冲区 |
| 文件 | 已预读输入，从启动 numactl 到 pidfd 指示退出，包含程序启动、读写与关闭 | 每次写新文件，另一编译器版本流式解压后交给 cmp，解压输出再核对摘要 |
| 资源 | wait4 取 CPU、峰值 RSS、上下文切换和文件系统计数。每约 4 ms 轮询进程线程数 | RSS 含进程完整生命周期，构建含子进程中最高的单个峰值。轮询可能错过短线程 |

不清系统页缓存，未强制持久写回。正式文件路径 `-O3` 各组的 `inblock` 中位数为 0。T8 源码与目标文件的 `oublock` 中位数为 56,800 和 32,080，不能与真实介质写入字节等同。并行内存路径将工作线程数设为 1、4、8、16，`jobSize` 为 1 MiB，文件路径对应 `-T1/-T4/-T8/-T16 -B1M`。同一档两套程序使用相同的 CPU 集合，可用核数随档位增加。

![内存与文件在各个工作线程档位的实测吞吐](assets/scaling.png)

## 5. 补充诊断

先完成主实验，每项在同一个目录按下列顺序单独执行。若本机限制性能事件访问，保留诊断并跳过需要该权限的步骤，不修改系统策略。完整复算已发布统计可直接使用本项目保存的各组数据。

```bash
mkdir private/pmu private/api private/window private/dispatch
make -rR -f scripts/pmu.mk TOOL=gcc OPT=2 private/pmu/{gcc2,gcc3,bs2,bs3}
make -rR -f scripts/api.mk TOOL=gcc OPT=2 private/api/{gcc3,bs3}
make -rR -f scripts/window.mk TOOL=gcc OPT=2 private/window/{gcc3,bs3} private/dispatch/{gcc3,bs3}
python3 -B scripts/supplement.py pmu --pilot
python3 -B scripts/supplement.py io --pilot
python3 -B scripts/api_probe.py --pilot
python3 -B scripts/supplement.py pmu
python3 -B scripts/supplement.py io
python3 -B scripts/api_probe.py
python3 -B scripts/hotspots.py
python3 -B scripts/codegen.py --dis logs/hotspots --save
python3 -B scripts/build_trace.py
python3 -B scripts/window.py dispatch --pilot
python3 -B scripts/window.py window --pilot
python3 -B scripts/window.py window
python3 -B scripts/window.py dispatch
python3 -B scripts/schedule.py --pilot
python3 -B scripts/schedule.py
python3 -B scripts/mix.py link
python3 -B scripts/mix.py pilot
python3 -B scripts/mix.py measure
```

### 构建任务排序

[trace.jsonl](measurements/trace.jsonl) 来自 12 次独立的 `-j8` 编译，定时包装器在每个 C 文件的编译命令外量取起止时间、CPU 时间和 RSS。只在此诊断和下面的顺序试验中加入包装器，每份产物均核对摘要。

| 编译器 | 优化 | 跨度 s | 平均在编任务 | 单任务尾段 s | 最后结束 | 中位数最大 | 该文件 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GCC | -O2 | 16.412 | 3.59 | 9.433 | zstd_lazy | zstd_lazy | 14.391 |
| 毕昇 | -O2 | 9.064 | 4.71 | 3.534 | zstd_lazy | zstd_lazy | 7.446 |
| GCC | -O3 | 19.019 | 3.80 | 10.057 | zstd_lazy | zstd_lazy | 16.797 |
| 毕昇 | -O3 | 9.658 | 4.70 | 3.819 | zstd_lazy | zstd_lazy | 7.928 |

[顺序对照](measurements/schedule.jsonl) 把 `make … zstd` 的目标改为 `make … lib/compress/zstd_lazy.o zstd`。保留 `-j8 -O3`、依赖关系与归档、链接次序，固定编译器做五轮配对。表中启动时间以第一份编译任务的启动为零点，单位为秒。降幅以各自原顺序的墙钟中位数为分母。

| 编译器 | 原启动 s | 提前后启动 s | 原墙钟 s | 提前后墙钟 s | 降幅 | 配对降幅 % |
| --- | --- | --- | --- | --- | --- | --- |
| GCC | 2.229 | 0.000 | 19.085 [19.057, 19.097] | 16.943 [16.937, 16.956] | +11.22% | +11.15 [+11.12, +11.23] |
| 毕昇 | 1.725 | 0.000 | 9.750 [9.733, 9.758] | 8.061 [8.050, 8.072] | +17.32% | +17.29 [+17.28, +17.51] |

![首轮编译单元起止时间，深色为最后完成的文件](assets/timeline.png)

### 异步 I/O、流式分段与匹配函数

- [异步读写](measurements/io.jsonl) 每个条件另做 7 轮，限定单核时 `--no-asyncio` 将文件路径线程数从 3 降到 1。`-O3` 源码解压提升 11.49% / 10.93%，但 T16 归档分别下降 3.19% / 2.05%。这里的分母为相应版本开启异步时的吞吐。
- [内存 API](measurements/api.jsonl) 通过同一驱动切换一次提交和分段提交。试跑记录样本帧摘要并交叉解码，另做 7 轮。单核的分段输入按照 `ZSTD_CStreamInSize` 递进，和 CLI 的压缩帧相同。
- [输入缓冲对照](measurements/window.jsonl) 固定地址和增长方式，只换实验性 `ZSTD_c_stableInBuffer`。变化会同时影响内部复制、历史窗口和编码结果。该选项要求整个输入保持有效且不被覆盖，仅在受控的内存实验中使用。稳定输入的压缩帧与一次性、普通流式两者均有不同，全部还原一致。
- [匹配器调用计数](measurements/dispatch.jsonl) 用另一个程序链接包装 `ZSTD_compressBlock_doubleFast` 及其 `_extDict` 入口，单独重复 3 轮，附硬件计数。每帧两个入口承担的字节数之和等于 tar 大小。一个流式 API 调用可能对应多个内部块。该组耗时不并入无包装的 7 轮。

| 单核输入 | 策略 | 流调用 | 普通路径 | extDict | MiB/s，G / 毕 | 吞吐提升 | 配对提升 % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 源码 | 默认缓冲 | 839 | 83 | 1003 | 116.25 / 106.79 | -8.14% | -7.86 [-10.78, -6.67] |
| 源码 | 稳定输入 | 839 | 1086 | 0 | 134.01 / 138.33 | +3.22% | +4.05 [+2.43, +5.10] |
| 目标文件 | 默认缓冲 | 483 | 74 | 746 | 104.74 / 95.62 | -8.71% | -8.34 [-9.97, -8.30] |
| 目标文件 | 稳定输入 | 483 | 820 | 0 | 116.69 / 122.50 | +4.98% | +5.61 [+3.96, +5.86] |

### 计数器、热点与代码生成

[硬件计数](measurements/pmu.jsonl) 仅读取测试线程的用户态事件，排除内核与 hypervisor，检查事件组启用与实际运行时长。实验机的 `perf_event_paranoid` 为 2，没有 perf 命令，使用 `perf_event_open`。以独立二进制包装驱动中的第三、第四次 MONOTONIC_RAW 调用，只覆盖预热后的库调用及少量计时开销。7 轮均不与主耗时合并。

[热点偏移](measurements/hotspots.json) 来自未包装的 `mem` 程序。请求 1 ms 间隔的进程 CPU 定时器，每个单核场景单独运行至少 10 秒。实际约 2,500 个样本，信号送达受内核粒度和合并影响。以程序起点归一化后，在 `nm` 和 `objdump` 中按符号范围映射。公开 [栈访问位置](measurements/codegen.json) 只含相对偏移和命中最多的指令。`scripts/codegen.py --dis logs/hotspots` 可从本轮反汇编重新检查含操作数的原始位置。

| 源码解压 | 符号字节 | 命中/样本 | ldr | ldp | str | stp | 最常命中的偏移和指令 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GCC | 2,356 | 1,947 / 2,503 | 25 | 18 | 19 | 20 | `+0x3b8 add x3, x23, x6` |
| 毕昇 | 2,432 | 2,035 / 2,531 | 32 | 13 | 55 | 10 | `+0x5b4 str x9, [sp, #96]` |

### 单个编译单元的交叉验证

[链接核对](measurements/mix_links.json) 记录原始成员摘要和每个替换组合。把同一优化等级下的一个目标文件换到另一套库的副本，核对全部 30 个成员及顺序。同源重新链接须得到原程序的 SHA-256。压缩选 `zstd_double_fast.o`，解压选 `zstd_decompress_block.o`。每行只改这一文件的编译器，其他 29 个成员、驱动、链接器、输入和核心固定。7 轮，吞吐单位 MiB/s。差异也可能受代码布局等因素影响，混合库仅用于定位。

| 输入 | 操作 | 其余 29 个文件 | 单文件 GCC | 单文件毕昇 | 吞吐提升 | 配对提升 % | 毕昇较快 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 源码 | 一次压缩 | GCC | 129.07 [128.86, 129.52] | 130.14 [129.21, 131.01] | +0.83% | +1.05 [+0.21, +1.33] | 5/7 |
| 源码 | 一次压缩 | 毕昇 | 132.56 [132.17, 132.66] | 133.74 [133.39, 134.19] | +0.89% | +1.12 [+0.77, +1.53] | 7/7 |
| 源码 | 分段压缩 | GCC | 115.58 [115.51, 115.70] | 105.91 [105.43, 106.01] | -8.37% | -8.55 [-8.73, -8.29] | 0/7 |
| 源码 | 分段压缩 | 毕昇 | 117.84 [117.72, 117.93] | 107.34 [107.26, 107.77] | -8.92% | -8.84 [-9.07, -8.47] | 0/7 |
| 源码 | 固定帧解压 | GCC | 691.13 [688.53, 698.57] | 588.52 [585.34, 594.97] | -14.85% | -14.49 [-16.39, -13.95] | 0/7 |
| 源码 | 固定帧解压 | 毕昇 | 694.92 [686.74, 700.30] | 588.90 [581.13, 598.73] | -15.26% | -15.14 [-15.88, -14.08] | 0/7 |
| 目标文件 | 一次压缩 | GCC | 115.42 [113.11, 115.65] | 116.28 [115.58, 117.37] | +0.74% | +0.44 [-0.33, +3.80] | 4/7 |
| 目标文件 | 一次压缩 | 毕昇 | 117.57 [116.51, 117.91] | 120.55 [119.91, 121.15] | +2.54% | +2.57 [+2.31, +2.98] | 6/7 |
| 目标文件 | 分段压缩 | GCC | 103.79 [102.98, 104.13] | 93.19 [92.45, 93.85] | -10.21% | -10.03 [-10.06, -9.76] | 0/7 |
| 目标文件 | 分段压缩 | 毕昇 | 104.89 [104.64, 105.24] | 94.67 [94.50, 95.02] | -9.75% | -9.83 [-10.06, -9.49] | 0/7 |
| 目标文件 | 固定帧解压 | GCC | 544.09 [536.80, 544.55] | 478.21 [471.28, 479.67] | -12.11% | -12.75 [-13.41, -10.76] | 0/7 |
| 目标文件 | 固定帧解压 | 毕昇 | 546.74 [545.91, 549.51] | 471.25 [469.71, 482.52] | -13.81% | -13.61 [-14.34, -11.61] | 0/7 |

[逐次数据](measurements/mix.jsonl) 中 `base` 为其他成员的来源，`tool` 只表示被换成员的编译器。试跑、预热和 [完整统计](results/tables.md) 分开。所有附加诊断与主实验共用 `config.py` 的基准种子，PMU、I/O、任务追踪、API、输入缓冲、入口计数、构建排序、单文件替换依次加 2 至 9。

### 先后次序对吞吐比较的影响

主实验给每对程序随机安排先后次序，11 轮内不保证两者先跑的次数相等。观察主实验后，选出两组先后次数相差较大的条件、一组分层后差异变号的条件和一组差异落在波动范围内的条件。保持可执行文件、输入、线程、绑核、校验和计时边界不变，单独复测这四个条件，结果不并入主实验。

```bash
python3 -B scripts/sequence.py pilot
python3 -B scripts/sequence.py run
python3 -B scripts/sequence.py verify
```

[试跑](measurements/sequence_pilot.jsonl) 16 次。[复测](measurements/sequence.jsonl) 前 16 次整组预热，另有 128 次正式调用。种子 516711，每轮打乱四个条件，单个条件连续测四次。每个条件有 4 轮按 GCC、毕昇、毕昇、GCC 顺序，4 轮反过来。每组两种编译器的平均出场位置相同，可以减小平稳的时间漂移带来的偏差。不能排除共享服务器的瞬时负载或其他干扰。

主测列按每对谁先跑拆分，列出配对吞吐差异中位数。复测按四次一组计算 `100 × (√(G₁G₂ / B₁B₂) − 1)`，G、B 代表各自的两次耗时，输入字节数相同，因此正值表示毕昇吞吐较高。再对 8 组取中位数和四分位数。逐组值与拆分次序的对照见[完整数表](results/tables.md)。

| 压缩条件 | 主测先跑次数 G / 毕 | 主测 G 先跑 | 主测毕先跑 | 复测差异 % [P25, P75] | 毕昇较快组数 |
| --- | --- | --- | --- | --- | --- |
| 源码 · 内存 T4 | 5 / 6 | -1.53% | +2.96% | +3.03 [+0.84, +5.26] | 7 / 8 |
| 源码 · 文件 T8 | 2 / 9 | +3.70% | +4.54% | +2.52 [+1.88, +3.65] | 8 / 8 |
| 源码 · 文件 T16 | 6 / 5 | +1.18% | +3.57% | +3.41 [+2.34, +4.35] | 8 / 8 |
| 目标文件 · 内存 T1 | 10 / 1 | +6.59% | +6.03% | +5.77 [+5.49, +6.06] | 8 / 8 |

## 6. 自己的结果

全部步骤成功后，在新工作目录中执行以下命令。若服务器没有绘图库，可只把该轮的 `scripts` 和 `measurements` 复制到分析环境后再绘图。

```bash
python3 -B scripts/analysis.py --out results
python3 -B scripts/tables.py --out results/tables.md
python3 -B scripts/plot.py --out assets
```

复跑会写入新的哈希和耗时。已发布的校验器针对本文固定版本、拓扑和实验设计。其他硬件或仅运行部分阶段时，请将自己的结果单列。公开版保留逐次读数、输入清单、程序摘要、命令及验证脚本，不附源码归档、编译器包、可执行文件、输入 tar、私有日志或整份反汇编。
