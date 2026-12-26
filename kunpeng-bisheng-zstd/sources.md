# 编译器、源码与测量依据

## 毕昇与公共工具

- [鲲鹏毕昇 C/C++ 编译器](https://www.hikunpeng.com/developer/hpc/bisheng) 用于确认 CPU 产品。参考[安装指南](https://www.hikunpeng.com/document/detail/zh/kunpengdevps/compilation/ug-bisheng/kunpengbisheng_06_0005.html)及[历史版安装说明](https://www.hikunpeng.com/doc_center/source/zh/kunpengdevkithistory/bisheng/hist-bisheng/kunpengbisheng_06_0005.html) 中的 openEuler 获取渠道。实验用 [OEPKGS 的 openEuler 22.03 LTS extras AArch64 包](https://repo.oepkgs.net/openeuler/rpm/openEuler-22.03-LTS/extras/aarch64/Packages/b/BiShengCompiler-4.2.0-1.aarch64.rpm)，只解包到工作目录。目标发行版为 openEuler，NixOS 上的适配由本项目验证。
- 本地从 [repomd.xml](https://repo.oepkgs.net/openeuler/rpm/openEuler-22.03-LTS/extras/aarch64/repodata/repomd.xml) 找到 [primary.xml.gz](https://repo.oepkgs.net/openeuler/rpm/openEuler-22.03-LTS/extras/aarch64/repodata/84acd61384f614578e9898b4fc40c82a02b9e338c93f29f37078a6219439ee0d-primary.xml.gz) 及 SHA-256，核对压缩文件后再按包记录校验 RPM。仓库元数据和 RPM 头均将此包标为 MIT。这里仅记录该版本的许可字段，各组件还需遵守随包条款。项目不分发编译器或任何安装文件，未做独立的发行者签名认证。若仓库轮换元数据，请按下表核对对应版本，勿跳过摘要检查。
- [patchelf 项目说明](https://github.com/NixOS/patchelf) 介绍如何指定 ELF 加载器和 RPATH。本项目通过 `--output` 保留原文件。[身份核验结果](measurements/identity.json) 记录原件、副本、GCC、加载器、归档器、汇编器和链接器的文件摘要。实际命令只替换了根路径，变量定义见 [env.sh](scripts/env.sh)。
- [GCC 14.3 优化选项](https://gcc.gnu.org/onlinedocs/gcc-14.3.0/gcc/Optimize-Options.html) 和 [Clang 17 命令指南](https://releases.llvm.org/17.0.1/tools/clang/docs/CommandGuide/clang.html) 用来区分优化等级、架构与调度目标。通用 Clang 文档不能证明厂商版本启用了某个优化。对具体产物的判断依赖驱动展开、实际目标文件、反汇编和独立采样。

## Zstandard 和语料

- 采用 [Zstandard v1.5.7 发行版](https://github.com/facebook/zstd/releases/tag/v1.5.7)，标签对应 [f8745da6ff1ad1e7bab384bd1f9d742439278e99](https://github.com/facebook/zstd/commit/f8745da6ff1ad1e7bab384bd1f9d742439278e99)。核对 [tar.gz](https://github.com/facebook/zstd/releases/download/v1.5.7/zstd-1.5.7.tar.gz) 和[配套摘要](https://github.com/facebook/zstd/releases/download/v1.5.7/zstd-1.5.7.tar.gz.sha256)。上游提供 [BSD 许可](https://github.com/facebook/zstd/blob/v1.5.7/LICENSE) 与 [GPLv2 许可](https://github.com/facebook/zstd/blob/v1.5.7/COPYING) 供选择。本项目引用未修改的上游 C 文件构建，不随附源码包和可执行文件。
- 对照 [CLI 手册](https://github.com/facebook/zstd/blob/v1.5.7/programs/zstd.1.md)、[参数解析](https://github.com/facebook/zstd/blob/v1.5.7/programs/zstdcli.c)、[文件路径](https://github.com/facebook/zstd/blob/v1.5.7/programs/fileio.c)、[异步读写池](https://github.com/facebook/zstd/blob/v1.5.7/programs/fileio_asyncio.c)，区分 `--single-thread`、`-T1` 和 `--no-asyncio`。与所下载发行包内的代码交叉核对。
- [公开 C API](https://github.com/facebook/zstd/blob/v1.5.7/lib/zstd.h) 与[并行压缩实现](https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/zstdmt_compress.c) 用于核对工作线程、任务大小与上下文复用。[RFC 8878](https://www.rfc-editor.org/rfc/rfc8878.html) 说明 Zstandard 帧和块格式。交叉还原校验比较输出原文，压缩字节串相同只作为附加观测。
- [CPython 3.13.5 发布页](https://www.python.org/downloads/release/python-3135/) 提供 [xz 原包](https://www.python.org/ftp/python/3.13.5/Python-3.13.5.tar.xz)。[PSF 许可及第三方组件声明](https://docs.python.org/3.13/license.html) 适用于相应文件。公开版提供文件顺序、大小、摘要、生成与验证程序，不分发 tar 和目标文件。源码清单来自发行包的普通文件，目标文件来自同一版本的一次本机构建，分别记录于 [source.jsonl](measurements/source.jsonl) 和 [objects.jsonl](measurements/objects.jsonl)。

## 文件指纹

以下为下载时固定的 SHA-256。复算入口为 [fetch.sh](scripts/fetch.sh) 和 [archives.py](scripts/archives.py)，生成的两个归档另见 [corpus.json](measurements/corpus.json)。

| 对象 | SHA-256 |
| --- | --- |
| BiShengCompiler-4.2.0-1.aarch64.rpm | `65f11a45d346967ca48514a496bdfeadc77c0346a0db96fc12d9040d0a4027aa` |
| repomd.xml 快照 | `5e13731050667125fbb3031d61b90d8862e972df6173e2981311da775e41b152` |
| primary.xml.gz | `84acd61384f614578e9898b4fc40c82a02b9e338c93f29f37078a6219439ee0d` |
| zstd-1.5.7.tar.gz | `eb33e51f49a15e023950cd7825ca74a4a2b43db8354825ac24fc1b7ee09e6fa3` |
| Python-3.13.5.tar.xz | `93e583f243454e6e9e4588ca2c2662206ad961659863277afcdb96801647d640` |

## Linux 统计口径

热路径对照以发行包内源文件为准。单线程分段逻辑见 [ZSTD_compressStream_generic](https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/zstd_compress.c#L6100-L6235)，一次性输入入口见 [ZSTD_compress2](https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/zstd_compress.c#L6568-L6596)。[稳定输入约束](https://github.com/facebook/zstd/blob/v1.5.7/lib/zstd.h#L2137-L2168)、[历史窗口更新](https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/zstd_compress_internal.h#L1346-L1389) 与[双快速匹配函数](https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/zstd_double_fast.c) 用来确定独立干预变量和计数入口。[序列解码源文件](https://github.com/facebook/zstd/blob/v1.5.7/lib/decompress/zstd_decompress_block.c) 用于核对采样命中的函数。

[GNU ld 选项](https://sourceware.org/binutils/docs/ld/Options.html)说明链接期的 `--wrap` 如何转发未定义引用。仅在独立诊断二进制中使用。[Arm AAPCS64 栈约束](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst) 与 [Armv8-A 指令集概览](https://developer.arm.com/-/media/Files/pdf/graphics-and-multimedia/ARMv8_InstructionSetOverview.pdf#page=17) 用于核对栈指针和成对访存指令。反汇编对象仅为自行构建的归档工具测试程序。

[wait4](https://man7.org/linux/man-pages/man2/wait4.2.html) 与 [getrusage](https://man7.org/linux/man-pages/man2/getrusage.2.html) 用于区分任务累计 CPU、单进程 RSS 高水位和文件系统 I/O 计数。[perf_event_open](https://man7.org/linux/man-pages/man2/perf_event_open.2.html) 的事件组只绑定当前线程，并排除内核与虚拟机监控程序。[setitimer](https://man7.org/linux/man-pages/man2/setitimer.2.html) 的 ITIMER_PROF 触发 SIGPROF，只在独立单线程诊断中启用。内核调度粒度和信号合并可能使采样间隔超过请求的 1 毫秒。
