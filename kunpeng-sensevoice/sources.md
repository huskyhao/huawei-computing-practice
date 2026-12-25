# 资料与授权

## SenseVoiceSmall

- 模型来自阿里巴巴通义实验室的 SenseVoice 团队。参阅 [SenseVoice 官方仓库](https://github.com/QwenAudio/SenseVoice)、[模型卡](https://huggingface.co/FunAudioLLM/SenseVoiceSmall)以及 An 等的 [FunAudioLLM 技术报告](https://arxiv.org/abs/2407.04051)。本文只测试普通话自动语音识别。
- [官方模型许可及澄清](https://github.com/QwenAudio/SenseVoice/blob/995f3f014d60436dd3f0272b1cad4daa6a46d35c/MODEL_LICENSE.md)载明 FunASR Model Open Source License Agreement v1.1 与 SenseVoiceSmall 的适用说明。模型权重、图、词表均由复现者从上游取得，未在项目中重发。
- 实测模型是 [sherpa-onnx 转换版](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/tree/2365baeacb507f821a0c8120fcee3d484dba7a07)。修订为 `2365baeacb507f821a0c8120fcee3d484dba7a07`。其[导出脚本](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/blob/2365baeacb507f821a0c8120fcee3d484dba7a07/export-onnx.py)给出了输入名称和动态 QUInt8 量化配置。本文使用这两份现成 ONNX，不再重复量化。模型摘要写在[获取脚本](scripts/fetch.sh)和[图检查记录](measurements/graphs.json)中。
- [模型前端配置](https://huggingface.co/FunAudioLLM/SenseVoiceSmall/blob/main/config.yaml)、[FunASR 的波形前端](https://github.com/modelscope/FunASR/blob/main/funasr/frontends/wav_frontend.py)、[sherpa-onnx 的低帧率拼接](https://github.com/k2-fsa/sherpa-onnx/blob/master/sherpa-onnx/csrc/lfr.cc)、[模型元数据读取](https://github.com/k2-fsa/sherpa-onnx/blob/master/sherpa-onnx/csrc/offline-sense-voice-model.cc)与 [kaldi-native-fbank](https://github.com/csukuangfj/kaldi-native-fbank)用于核对窗长、特征维度、边界填充和语言设置。本文自行实现 Python 调用和 CTC 贪心解码。

## 数据集和试听样例

- 数据来自 Google 的 [FLEURS 数据卡](https://huggingface.co/datasets/google/fleurs)及 Conneau 等的 [FLEURS 原始论文](https://arxiv.org/abs/2205.12446)。[普通话简体中文测试分区](https://huggingface.co/datasets/google/fleurs/tree/70bb2e84b976b7e960aa89f1c648e09c59f894dd/data/cmn_hans_cn)固定修订 `70bb2e84b976b7e960aa89f1c648e09c59f894dd`。使用 `test.tsv` 第四列和 `audio/test.tar.gz`，归档 SHA-256 见 [fetch.sh](scripts/fetch.sh)。
- 原始数据及摘录遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。感谢 Google FLEURS 作者与录音贡献者。公开文件保留句子编号、源文件名、原始音频摘要、参考文本、预测、词元编号和测量数据，未重发整个音频包。统计前去掉空白、统一大小写与兼容字符并去标点。四条试听摘录由原 16 kHz 单声道浮点 WAV 转成同采样率 PCM16，仅做格式转换，索引和摘要见[样例记录](measurements/examples.json)。这些是真人朗读的识别输入，未作声音合成或音色复刻。

- [遗址朗读原始声波](samples/heritage-f32.wav)为同一 FLEURS 测试分区内的 `14910853651320017401.wav` 原文件，按 Google FLEURS 的 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可仅更改文件名。随附其 [PCM16 版本](assets/heritage.wav)，用于区分波形采样精度变化和模型量化。原始浮点文件仅含 fmt、fact、data 三个 RIFF 块。

## 引擎与平台

- [ONNX Runtime 量化文档](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html)区分动态量化和静态量化。[线程池说明](https://onnxruntime.ai/docs/performance/tune-performance/threading.html)说明算子内并行度、线程空转和亲和性。
- [鲲鹏性能调优指南中的 NUMA 优化](https://www.hikunpeng.com/document/detail/zh/perftuning/tuningtip/kunpengtuning_12_0014.html)给出同节点约束的背景。[taskset 手册](https://man7.org/linux/man-pages/man1/taskset.1.html)说明 CPU 亲和性。[Linux getrusage 手册](https://man7.org/linux/man-pages/man2/getrusage.2.html)用于核实峰值常驻集单位。本实验未锁定内存页位置，也未修改系统调度策略。
