# NumPy切片不能直接当连续输入：昇腾pyACL输入布局与拷贝实测

在 Orange Pi AIpro 的 Ascend310B1 上，把 NumPy 数组接到 pyACL 输入端时，需要分清数组的逻辑顺序、底层存储顺序和设备复制接口实际看到的字节序列。两个数组即使形状、类型和元素完全相同，其首地址也未必代表同一种连续布局。

固定一个 batch=32 的数字分类 OM，比较四种正确输入路径，另设一个错误路径做负对照。连续输入改用 ctypes 指针，并没有在所测实现中胜过 bytes；对非连续切片，先连续化再取指针则略快。布局正确性比减少一个 Python 对象更重要。

## 相同元素，为什么复制出不同数据

模型输入为 (32, 64) 的 float32，长度 8192 字节。C 连续数组的 strides 是 (256, 4)。构造一个 (32, 128) 的底层数组，只取偶数列：

    backing = np.full((32, 128), -777.0, dtype=np.float32)
    backing[:, ::2] = contiguous_input
    view = backing[:, ::2]
    assert np.array_equal(view, contiguous_input)
    assert view.strides == (512, 8)

视图中相邻逻辑元素的物理地址相隔 8 字节。直接从 view.ctypes.data 复制 8192 字节，会混入填充值，也无法按逻辑顺序取得全部输入。设备复制接口只收到地址和长度，不会替 Python 解释 NumPy strides。

两种正确准备方式是按 C 顺序生成 bytes，或者先连续化：

    payload = view.tobytes(order="C")
    source_ptr = acl.util.bytes_to_ptr(payload)

    owner = np.ascontiguousarray(view, dtype=np.float32)
    assert owner.flags.c_contiguous and owner.nbytes == 8192
    source_ptr = int(owner.ctypes.data)

后续均使用相同的同步 acl.rt.memcpy；payload 或 owner 的生命周期覆盖复制完成。指针方法仍然复制到常驻设备输入内存，非连续输入还需要连续化，不能称为“零拷贝”。

## 控制条件与计时

环境为 CANN 8.0.0、Python 3.10.12、NumPy 1.24.0，ACL_DEVICE=0。应用固定 CPU 2，OpenMP 和 OpenBLAS 各用一个线程。模型输出为 (32, 10)，长度 1280 字节。

四条路径分别为连续数组加 bytes、连续数组加指针、非连续视图加 bytes、非连续视图加连续化与指针。它们使用相同逻辑输入、常驻模型、设备 I/O 内存和 Dataset，以及相同输出读取方法。

每条路径先预热 60 次。9 轮内随机排列四条路径，每轮各计时 1200 个完成请求，共 43,200 条。分阶段记录打包与指针准备、同步复制、同步执行和输出读取；总时延覆盖这四部分，排除模型加载、CSV 写入与正确性比较。

指针路径包含连续性和长度断言、ascontiguousarray 与 ctypes.data 构造；bytes 路径包含 tobytes 与 bytes_to_ptr。因此比较的是完整 Python 实现，不能把差异全部归因于某一个函数。计时器对的中位开销为 0.271 微秒，未做扣除。

## 从端到端结果判断收益

| 输入路径 | 记录数 | 打包 p50 / us | 拷贝 p50 / us | 执行 p50 / us | 总时延 p50 / us | 总时延 p95 / us |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| c_bytes | 10800 | 5.646 | 8.166 | 65.376 | 91.564 | 99.043 |
| c_pointer | 10800 | 13.834 | 8.875 | 68.115 | 104.418 | 113.211 |
| strided_bytes | 10800 | 28.083 | 8.480 | 66.064 | 115.460 | 130.545 |
| strided_pointer | 10800 | 20.625 | 9.063 | 69.043 | 111.709 | 121.064 |

p50 和 p95 按各路径 10,800 条请求计算，单位为微秒。各阶段的中位数不能相加当作总时延中位数。

![输入布局与完成请求时延](assets/input-layout-latency.png)

连续输入的总时延 p50 为 91.564 微秒（bytes）与 104.418 微秒（指针实现）。对同轮平均时延做配对，bytes 均值除以指针均值的比值中位数为 0.864，9 轮均小于 1。省去显式 bytes 对象，并不保证完成请求更快。

非连续输入中，bytes 路径总时延 p50 为 115.460 微秒，连续化加指针为 111.709 微秒。配对轮均值比值中位数为 1.044，范围为 1.027–1.052。打包 p50 从 28.083 降到 20.625 微秒，整体收益却明显更小，不能把打包收益直接当作服务加速比。

执行阶段中位数也随路径变化。没有硬件 trace 或单函数消融，不能据此认定某个缓存或设备调度机制就是原因。

## 负对照与正确性

四条正确路径在 360 个测试样本上均识别正确 352 个，类别与 CPU 参考完全一致；相同 OM 在四条路径下的 logits 逐位一致。43,200 次正式计时结束后逐次比较输出，也全部通过。

CPU 浮点参考与 OM 输出不要求逐位相等，最大绝对 logit 误差为 0.0366211。这里的强一致性检查是不同输入路径是否改变相同 OM 的输出；CPU 参考另检查预测类别。

错误路径只在未计时诊断中执行：把非连续视图的原始首地址直接当连续数据复制。首批 320 个 logits 全部变化，最大绝对差为 11898.9375。调用成功且输出有限，并不代表输入语义正确，不能将这种路径算成有效优化。

## 复现与边界

先按 README 准备相同模型、数据及既有运行环境，再运行：

    bash scripts/prepare_inputs.sh
    taskset -c 2 bash scripts/run.sh --label rerun --rounds 9 --repeats 1200
    python scripts/analyze.py --check

最后一条复核交付的 formal 快照；rerun 另存结果，不覆盖原记录。完整代码、CSV、模型哈希和负对照输出均保存在实验目录。

设备管理工具在测量前后报告 Alarm，后台负载较高。推理返回码、输出和正确性检查均通过，但没有进行告警诊断或健康隔离，也没有修改设备状态。这些数值只代表保存的环境，不能作为设备标称性能，其他输入规模或运行形态需要重新验证。

工程上应先明确形状、dtype、连续性和对象生命周期，再比较完成请求的总成本。相关系列基础材料见 [GitHub 合集](https://github.com/huskyhao/huawei-computing-practice)，完整外部资料集中在 sources.md。
