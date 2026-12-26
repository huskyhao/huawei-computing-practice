# 鲲鹏与昇腾技术实践

统一整理鲲鹏服务器和昇腾开发板上的实机实验、技术博客、复现脚本与公开数值结果。后续实验继续新增子目录，统一在本仓库维护。

## 图片放大与构建归档

- [昇腾 310B1 部署Real-ESRGAN 实战](orangepi-ascend-realesrgan/blog.md)用一张自制板卡图走通 ONNX、ATC 和 pyACL，逐处核对接口轮廓、走线和小字。[三列同尺度对比](orangepi-ascend-realesrgan/assets/details.png) · [分块误差热图](orangepi-ascend-realesrgan/assets/heatmap.png) · [部署与复核](orangepi-ascend-realesrgan/README.md)
- [鲲鹏服务器横向对比毕昇和 GCC 编译 Zstandard](kunpeng-bisheng-zstd/blog.md)用同一份源码构建四套程序，分开测量全量构建、单核压缩、多线程归档和恢复。[构建成本](kunpeng-bisheng-zstd/assets/build.png) · [线程扩展性](kunpeng-bisheng-zstd/assets/scaling.png) · [复现与复核](kunpeng-bisheng-zstd/README.md)

## 小模型部署

- [昇腾 310B1 上的 YOLOX-Nano 与 Tiny](orangepi-ascend-yolox/blog.md)从 ATC 编译到 pyACL 画框，按 5,000 张图片对照 CPU 与 NPU 的检测结果，拆分解码、传输、执行与后处理时间。[实机检测效果](orangepi-ascend-yolox/assets/examples.png) · [部署与复核](orangepi-ascend-yolox/README.md)
- [鲲鹏上的 SenseVoiceSmall 普通话转写](kunpeng-sensevoice/blog.md)按 945 条录音核对动态量化前后的字错率，并在同一组 16 核上比较单进程和多进程。[试听羽毛例句](kunpeng-sensevoice/assets/feathers.wav) · [两种模型的转写](kunpeng-sensevoice/measurements/examples.json) · [部署与复核](kunpeng-sensevoice/README.md)
- [在昇腾 310B1 上识别中文文本行](orangepi-ascend-ppocrv4/blog.md)使用同一份 PP-OCRv4 ONNX，对照板端 CPU 与两档静态 OM。可查看[实际输入与识别文本](orangepi-ascend-ppocrv4/assets/examples.png)，或直接运行[单行识别程序](orangepi-ascend-ppocrv4/scripts/read_line.py)。
- [在鲲鹏上生成中文语音播报](kunpeng-kokoro-tts/blog.md)通过 Kokoro 预置音色比较 1、2、4、8 线程，提供[短句音频](kunpeng-kokoro-tts/assets/short.wav)和[长句音频](kunpeng-kokoro-tts/assets/long.wav)。

## 实验目录

| 平台 | 实验 | 正文 | 项目与复现 |
| --- | --- | --- | --- |
| 鲲鹏 TaiShan-v110 | GCC 自动向量化、NEON 与单核求和吞吐 | [技术博客](kunpeng-simd-sum-lab/blog.md) | [项目说明](kunpeng-simd-sum-lab/README.md) |
| 鲲鹏 TaiShan-v110 | 伪共享、缓存行填充、LSE 与 LL/SC 原子指令 | [技术博客](kunpeng-false-sharing-lab/blog.md) | [项目说明](kunpeng-false-sharing-lab/README.md) |
| 鲲鹏 TaiShan-v110 | CPU 亲和性、NUMA 页位置与本地/远端访存 | [技术博客](kunpeng-numa-locality/blog.md) | [项目说明](kunpeng-numa-locality/README.md) |
| 鲲鹏 TaiShan-v110 | 独立随机指针链与内存级并行 | [技术博客](kunpeng-memory-level-parallelism/blog.md) | [项目说明](kunpeng-memory-level-parallelism/README.md) |
| 鲲鹏 TaiShan-v110 | 矩阵转置、缓存分块与共享负载双时钟 | [技术博客](kunpeng-transpose-blocking/blog.md) | [项目说明](kunpeng-transpose-blocking/README.md) |
| 鲲鹏 TaiShan-v110 | LSE 原子内存序、争用与 GCC 指令映射 | [技术博客](kunpeng-atomic-memory-order/blog.md) | [项目说明](kunpeng-atomic-memory-order/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | ONNX 转 OM、pyACL 数字分类与静态 batch 测试 | [技术博客](orangepi-ascend-onnx-om-lab/blog.md) | [项目说明](orangepi-ascend-onnx-om-lab/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | 同步/异步推理、分组等待与双 Stream | [实验报告](orangepi-ascend-async-streams/report.md) | [项目说明](orangepi-ascend-async-streams/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | 模型常驻、Dataset 与 I/O 内存复用、独立进程启动 | [技术博客](orangepi-ascend-resource-reuse/blog.md) | [项目说明](orangepi-ascend-resource-reuse/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | NumPy 输入布局、连续化与 pyACL 同步拷贝 | [技术博客](orangepi-ascend-input-layout/blog.md) | [项目说明](orangepi-ascend-input-layout/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | 同步/异步 D2D 复制与完成计时 | [技术博客](orangepi-ascend-memcpy-synchronization/blog.md) | [项目说明](orangepi-ascend-memcpy-synchronization/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | ATC 精度策略、数值误差与分类指标 | [技术博客](orangepi-ascend-precision-modes/blog.md) | [项目说明](orangepi-ascend-precision-modes/README.md) |
| 鲲鹏 TaiShan-v110 | 同多重集合的分支模式与无分支求和 | [技术博客](kunpeng-branch-patterns/blog.md) | [项目说明](kunpeng-branch-patterns/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | 跨 Stream Event 依赖、主机屏障与回收成本 | [技术博客](orangepi-ascend-event-dependency/blog.md) | [项目说明](orangepi-ascend-event-dependency/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | CPU 归一化、uint8 输入与 ONNX 图内预处理 | [技术博客](orangepi-ascend-graph-preprocessing/blog.md) | [项目说明](orangepi-ascend-graph-preprocessing/README.md) |
| 鲲鹏 TaiShan-v110 | 匿名内存需求分页、可写预填充与阶段缺页 | [技术博客](kunpeng-demand-paging/blog.md) | [项目说明](kunpeng-demand-paging/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | 动态 batch 档位、补零与拆批 | [技术博客](orangepi-ascend-dynamic-batch/blog.md) | [项目说明](orangepi-ascend-dynamic-batch/README.md) |
| 鲲鹏 TaiShan-v110 | CRC32 指令、四包交错与定长循环展开 | [技术博客](kunpeng-crc32-interleave/blog.md) | [项目说明](kunpeng-crc32-interleave/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | 双模型串联、共享中间缓冲区与合并推理 | [技术博客](orangepi-ascend-model-handoff/blog.md) | [项目说明](orangepi-ascend-model-handoff/README.md) |
| 鲲鹏 TaiShan-v110 | AoS 与 SoA 内存布局、字段数与遍历顺序 | [技术博客](kunpeng-aos-soa/blog.md) | [项目说明](kunpeng-aos-soa/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | PP-OCRv4 中文行识别、CPU 与 NPU、输入宽度和 CTC | [技术博客](orangepi-ascend-ppocrv4/blog.md) | [项目说明](orangepi-ascend-ppocrv4/README.md) |
| 鲲鹏 TaiShan-v110 | Kokoro 中文语音合成、线程数与实时率 | [技术博客](kunpeng-kokoro-tts/blog.md) | [项目说明](kunpeng-kokoro-tts/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | YOLOX 目标检测、OM 转换、整图延迟和召回率 | [技术博客](orangepi-ascend-yolox/blog.md) | [项目说明](orangepi-ascend-yolox/README.md) |
| 鲲鹏 TaiShan-v110 | SenseVoiceSmall 普通话识别、动态量化、并发转写 | [技术博客](kunpeng-sensevoice/blog.md) | [项目说明](kunpeng-sensevoice/README.md) |
| 昇腾 Ascend310B1 / Orange Pi AIpro | 昇腾 310B1 部署Real-ESRGAN 实战 | [部署教程](orangepi-ascend-realesrgan/blog.md) | [项目说明](orangepi-ascend-realesrgan/README.md) |
| 鲲鹏 TaiShan-v110 | 鲲鹏服务器横向对比毕昇和 GCC 编译 Zstandard | [实验报告](kunpeng-bisheng-zstd/blog.md) | [项目说明](kunpeng-bisheng-zstd/README.md) |

共 26 个独立项目。各篇正文记录具体软硬件、应用输入或微基准、计时范围和适用边界。

## 仓库结构

```text
huawei-computing-practice/
├── README.md
├── kunpeng-simd-sum-lab/
├── kunpeng-false-sharing-lab/
├── kunpeng-numa-locality/
├── kunpeng-memory-level-parallelism/
├── kunpeng-transpose-blocking/
├── kunpeng-atomic-memory-order/
├── kunpeng-branch-patterns/
├── kunpeng-demand-paging/
├── kunpeng-crc32-interleave/
├── kunpeng-aos-soa/
├── kunpeng-kokoro-tts/
├── kunpeng-sensevoice/
├── kunpeng-bisheng-zstd/
├── orangepi-ascend-onnx-om-lab/
├── orangepi-ascend-async-streams/
├── orangepi-ascend-resource-reuse/
├── orangepi-ascend-input-layout/
├── orangepi-ascend-memcpy-synchronization/
├── orangepi-ascend-precision-modes/
├── orangepi-ascend-event-dependency/
├── orangepi-ascend-graph-preprocessing/
├── orangepi-ascend-dynamic-batch/
├── orangepi-ascend-model-handoff/
├── orangepi-ascend-ppocrv4/
├── orangepi-ascend-yolox/
└── orangepi-ascend-realesrgan/
```

各项目都是普通目录，一次克隆即可获取完整公开内容：

```bash
git clone https://github.com/huskyhao/huawei-computing-practice.git
cd huawei-computing-practice
```

阅读相应项目 README 后运行其验证或复现脚本。鲲鹏项目的已保存数值结果可用普通电脑上的 Python 复核；重新执行硬件实验需要相应 AArch64 环境。昇腾项目重新推理需要匹配目标设备的 CANN，并在目标环境生成模型。

## 公开材料与原始记录

YOLOX 项目提供数值标注、四份逐框预测、COCOeval 计数和 3,456 条正式请求。SenseVoiceSmall 项目提供 1,890 份转写、1,120 条正式串行请求、640 个并发对照任务、1,344 个入队顺序对照任务和四条授权试听。两者都可以单独在项目根目录运行 `python -B scripts/verify.py` 离线复核，模型由各自下载脚本获取并校验。

公开目录包含正文、配图、源码、复现步骤及脱敏后的数值结果。连接配置、凭证、个人目录、完整机器环境日志和板端模型二进制不作为本次新增公开材料上传；原始实验材料保留在本地及相应实验设备。各项目的公开版说明列出了具体范围。

其中异步 Stream 实验保留 19,200 条完成窗口记录和四个最小诊断对照的脱敏结果，性能数值与本地完整记录一致。

资源复用实验保留 24,000 条逐请求计时和 12 个独立进程的阶段记录，附可在普通电脑上运行的统计复核脚本。

各实验的公开内容和迁移前的完整 Git 提交历史均集中保存在本仓库，按上述子目录访问与复现。

输入布局实验保留 43,200 条完成请求计时及非连续输入负对照摘要；内存级并行实验保留 90 条批次计时、180 次页面位置检查及正式构建汇编。两个新增目录均提供分类标签和标准库统计复核脚本。

复制同步实验保留 1296 个完成窗口、20,736 次正式调用与字节验证计数；矩阵转置实验保留 135 条双时钟批次、270 次全页查询与标量构建汇编。

精度策略实验保留同一源图的三次独立编译证据、32,400 条完成请求及误差摘要；原子内存序实验保留 81 条计数对照、162 次页面位置查询与 GCC 的真实 RMW 汇编。

Event 依赖实验保留 2160 个正式窗口、4320 次链内复制及两种完成边界；分支模式实验保留 144 条批次、288 次页面位置查询、精确求和与实际 tbz/umaddl 汇编。分类标签均随 metadata.json 交付。

图内预处理实验保留同一权重的两次独立编译、24,300 条逐请求计时和跨路径数值一致性证据；需求分页实验保留 162 条独立映射记录、阶段缺页与精确 VMA 驻留量、162 次全页位置查询及独立内核检查。两项均附本地可复核统计和分类标签。

动态 Batch 实验保留 47,520 条正式请求，比较补零、拆批与增加 64 档。鲲鹏 CRC32 实验保留 242 批正式计时、968 个校验结果和两组反汇编，可独立复核通用与定长代码的差异。

双模型串联实验保留 13,200 条分段计时和 13,200 条仅计完整请求的对照数据，可从固定种子重建中间特征和输出。鲲鹏内存布局实验保留 352 批逐条扫描和 88 批遍历顺序对照，附编译器向量化报告与反汇编。
