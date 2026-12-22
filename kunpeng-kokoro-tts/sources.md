# 参考资料、版本和样例来源

## 语音合成

1. [hexgrad / Kokoro-82M-v1.1-zh 模型卡](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh) 和 [Kokoro 源码](https://github.com/hexgrad/kokoro)。模型卡说明中文训练数据由 LongMaoData 提供，列出 8200 万参数、授权方式和架构。模型卡里的权重哈希对应原始模型，部署脚本校验的是下方 ONNX 发布包。
2. [sherpa-onnx 的 Kokoro 模型列表](https://k2-fsa.github.io/sherpa/onnx/tts/pretrained_models/kokoro.html)、[v1.1-zh 音色编号与采样率](https://k2-fsa.github.io/sherpa/onnx/tts/all/Chinese-English/kokoro-multi-lang-v1_1.html) 和 [相应的合入记录](https://github.com/k2-fsa/sherpa-onnx/pull/1942)。本实验使用 [INT8 归档](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-int8-multi-lang-v1_1.tar.bz2)，语速 1.0，中文预置音色 zf_001，编号 3。
3. [Li 等，StyleTTS 2](https://arxiv.org/abs/2306.07691) 与 [Kaneko 等，iSTFTNet](https://arxiv.org/abs/2203.02395)。两篇为 Kokoro 模型卡列出的架构资料。Kokoro 采用的子集和配置以模型卡为准。
4. [sherpa-onnx v1.13.4 的 Kokoro 前端](https://github.com/k2-fsa/sherpa-onnx/blob/v1.13.4/sherpa-onnx/csrc/kokoro-multi-lang-lexicon.cc)、[分段生成和静音处理](https://github.com/k2-fsa/sherpa-onnx/blob/v1.13.4/sherpa-onnx/csrc/offline-tts-kokoro-impl.h) 与 [音色向量选择及 ONNX 调用](https://github.com/k2-fsa/sherpa-onnx/blob/v1.13.4/sherpa-onnx/csrc/offline-tts-kokoro-model.cc)。依据这些实现核对计时边界与两段短句输入。

## 核验和运行环境

5. [Zipformer Small 中文识别模型卡](https://huggingface.co/k2-fsa/icefall-asr-zipformer-wenetspeech-small)、[固定版本的文件树](https://huggingface.co/k2-fsa/icefall-asr-zipformer-wenetspeech-small/tree/fce700ecd587c46c5609bd77638f11dca2dcd16f)、[sherpa-onnx 的离线 Transducer 说明](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/offline-transducer/zipformer-transducer-models.html) 和 [Yao 等，Zipformer](https://arxiv.org/abs/2310.11230)。识别器仅用于转写本实验的合成语音，未使用该仓库的测试音频。
6. [sherpa-onnx 会话选项](https://github.com/k2-fsa/sherpa-onnx/blob/v1.13.4/sherpa-onnx/csrc/session.cc)、[ONNX Runtime 线程管理](https://onnxruntime.ai/docs/performance/tune-performance/threading.html)、[性能剖析文档](https://onnxruntime.ai/docs/performance/tune-performance/profiling-tools.html) 和 [Python 接口](https://onnxruntime.ai/docs/api/python/api_summary.html)。线程配置传给会话，操作系统实际调度与算子并行度还会影响 CPU 时间。
7. [NixOS Python 文档](https://wiki.nixos.org/wiki/Python)、[uv 独立环境](https://docs.astral.sh/uv/pip/environments/)、[taskset 手册](https://man7.org/linux/man-pages/man1/taskset.1.html) 和 [Python 计时接口](https://docs.python.org/3/library/time.html)。分别用于处理动态库依赖、隔离包、限定 CPU 集合及确定墙钟和进程 CPU 时间范围。

## 可公开范围

- Kokoro v1.1-zh 模型卡和下载包的 LICENSE 标明 Apache-2.0。Zipformer 模型卡也标明 Apache-2.0。各模型按上游页面下载，归档和四个识别文件的 SHA-256 均在 [fetch.sh](scripts/fetch.sh) 中。未分发模型、词典、音色向量或运行库。
- 两条图书馆提示语为实验编写。两段 WAV 使用模型自带的中文音色在实机上生成，没有采集或上传真人参考音频，也没有复制上游试听样例。音频只展示本实验输出。
- [短句](assets/short.wav) 和 [长句](assets/long.wav) 都是第 1 轮 8 线程生成的原始 WAV。其 SHA-256 可和 [逐请求记录](measurements/formal/requests.csv) 及 [回识结果](measurements/formal/asr.json) 三方交叉核对。
