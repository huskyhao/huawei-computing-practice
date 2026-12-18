# 鲲鹏单核 AoS 和 SoA 扫描实验

[实验报告](blog.md) · [配图](assets/aos-soa.png) · [主实验结果](measurements/formal/table.md) · [遍历顺序对照](measurements/order/table.md) · [资料](sources.md) · [公开范围](PUBLICATION.md)

每条记录有 8 个无符号 32 位整数。主实验逐条累加前 1、2、4 或 8 个字段，比较 AoS 与 SoA，并分别关闭和允许自动向量化。全字段对照复用允许自动向量化的目标文件，额外测试按地址连续求总和。

## 离线复核

普通电脑上的 Python 3.12 或 3.13 标准库即可。执行以下命令，第一条从数据复算，第二条额外检查可公开文件清单、文章表格和实测指令特征。

```bash
python scripts/analyze.py --check
python scripts/verify_artifacts.py
```

令记录数为 N，读取前 K 个字段，下标从零开始。数据值为 `(i+1) × (j+3) + 17 × (j+1)²`。C 驱动逐次核对扫描结果，CSV 保留每批第一个结果和本批通过次数。离线脚本用以下闭式公式独立验证每批结果。

```text
sum = N(N+1)/2 × K(K+5)/2 + 17N × K(K+1)(2K+1)/6
```

两组正式记录总计 440 批，451,000 遍求和，880 次输入全页查询。预实验 40 批不计入正式统计。`wall_ns` 使用 `CLOCK_MONOTONIC_RAW`，`cpu_ns` 使用 `CLOCK_THREAD_CPUTIME_ID`。每批的纳秒每条等于计时值除以 `rows × reps`。配对比值在同一轮、同一规模、同一编译配置及相同字段数下计算。`summary.json` 还给出线程 CPU 时间对应的比值、范围和胜出轮数。

重绘需要 Matplotlib 和中文字体，可用环境变量 `CJK_FONT` 指定路径。`python scripts/make_figure.py` 从两组正式 CSV 生成 `assets/aos-soa.png`。不同字体与绘图库可能改变图片字节，建议先在副本中重画。

## 实机重跑

使用小端 AArch64 Linux、4 KiB 系统页、支持 `-mtune=tsv110` 的 GCC 14.3.0 和 UBSan、GNU Binutils 2.44、numactl、Python 3、Bash、sed 和常用 GNU 工具。需要 CPU 4、NUMA 节点 0 与查询自身页面位置的权限。正式运行的两个数据集分别同时持有两份布局，合计约 256.25 MiB，另有程序和查询数组等少量开销。

在实验目录执行。每项须使用新标签，先运行主实验，后运行依赖其目标文件的对照组。

```bash
bash scripts/run.sh smoke pilot
bash scripts/run_order.sh smoke_order smoke
python3 scripts/analyze.py --label smoke --write
python3 scripts/analyze.py --label smoke_order --write

bash scripts/run.sh main_test formal
bash scripts/run_order.sh order_test main_test
python3 scripts/analyze.py --label main_test --write
python3 scripts/analyze.py --label order_test --write
```

运行记录写入 `measurements/<标签>/`、`logs/` 和 `build/<标签>/`。`--write` 只新建统计文件，再次核对同一标签时改用 `--check`。新运行的完整日志可能带有机器信息，转发前请参考 [公开范围](PUBLICATION.md)。

## 代码和数据

| 文件 | 用途 |
| --- | --- |
| [src/kernels.c](src/kernels.c) | 8 个 C 求和函数分别用两组编译选项构建。每项先转换为 64 位后累加 |
| [src/bench.c](src/bench.c) | 数据生成、逐元素检查、求和校验、预热、双时钟和整片 NUMA 位置查询 |
| [src/order.c](src/order.c) | 复用主实验中的数据和测量辅助函数。按记录时调用各布局的 8 字段函数，按地址时统一使用 `auto_soa1` 并传入 `8N` 个元素 |
| [主实验计划](scripts/plan.py) 与 [对照计划](scripts/order_plan.py) | 分别用随机种子 73191 和 73192 生成每轮完整的随机顺序 |
| [measurements/formal](measurements/formal) 与 [measurements/order](measurements/order) | 主实验 352 批、对照组 88 批，均含 11 轮和实际反汇编 |
| [measurements/pilot](measurements/pilot) 与 [measurements/pilot_order](measurements/pilot_order) | 预实验使用 4,096 条和 131,072 条记录，每种配置一批 |
| [设备摘要](measurements/environment.json) | 平台版本、运行绑定和两组正式测试开始及结束时的一分钟平均负载 |
| [metadata.json](metadata.json) | 文章标题、分类及标签 |
