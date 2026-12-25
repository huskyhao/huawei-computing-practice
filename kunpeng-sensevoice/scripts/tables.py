"""Render the article tables from the measured values only."""

from common import MODELS, THREADS, ROOT, read
from stats import launch

BASE = ROOT / "measurements"


def table(head, rows):
    def line(cols):
        return "| " + " | ".join(str(x) for x in cols) + " |"

    align = ["---" if i == 0 or len(head) == 2 else "---:" for i in range(len(head))]
    return "\n".join([line(head), line(align), *(line(data) for data in rows)])


def tables():
    e = read(BASE / "environment.json")
    p = e["packages"]
    out = {}
    out["environment"] = table(
        ["项目", "实测配置"],
        [
            (
                "处理器",
                f"双路 {e['cpu']}，每路 {e['cores_per_socket']} 核，共 {e['cpus']} 核，{e['arch']}",
            ),
            (
                "NUMA 与内存",
                f"{e['numa_nodes']} 个节点，系统内存 {e['memory_kib'] / 2**20:.2f} GiB，实验使用节点 0 的 CPU 8–23",
            ),
            ("系统与内核", f"{e['os']}，Linux {e['kernel']}"),
            (
                "工具链",
                f"Python {e['python']}，uv {e['uv']}，taskset {e['taskset']}，Python 运行时 glibc {e['python_glibc']}",
            ),
            ("推理", f"ONNX Runtime {p['onnxruntime']}，CPUExecutionProvider，ONNX {p['onnx']}"),
            (
                "前后处理",
                f"NumPy {p['numpy']}，kaldi-native-fbank {p['kaldi-native-fbank']}，SoundFile {p['soundfile']}",
            ),
            ("模型", "SenseVoiceSmall，sherpa-onnx 导出 v2，修订 2365baea，opset 13"),
        ],
    )
    graphs = read(BASE / "graphs.json")
    init = launch(BASE / "load.json")
    out["startup"] = table(
        ["模型", "文件 MiB", "引擎就绪 ms", "首条处理 ms", "峰值 RSS MiB"],
        [
            (
                m.upper(),
                f"{graphs[m]['bytes'] / 2**20:.2f}",
                *(f"{init[m][key]:.1f}" for key in ("load_ms", "first_ms", "peak_mib")),
            )
            for m in MODELS
        ],
    )
    quality = read(BASE / "quality/summary.json")
    comparisons = []
    for k, label in (("all", "全部"), ("han", "纯汉字"), ("mixed", "混合")):
        entry = quality[k]
        comparisons.append(
            (
                label,
                entry["count"],
                f"{entry['chars']:,}",
                *(f"{entry[m]['edits']:,} / {entry[m]['cer']:.3f}%" for m in MODELS),
                f"{entry['delta_pp']:+.3f}",
            )
        )
    out["quality"] = table(
        ["参考文本", "条数", "字符数", "FP32 编辑数 / CER", "INT8 编辑数 / CER", "差值（百分点）"],
        comparisons,
    )
    timings = read(BASE / "formal/summary.json")["configs"]
    rows = []
    for model in MODELS:
        for count in THREADS:
            v = timings[f"{model}_{count}"]
            rows.append(
                (
                    model.upper(),
                    count,
                    *(f"{v[key]:.1f}" for key in ("pre_ms", "ort_ms", "ctc_ms", "p50_ms", "p95_ms")),
                    f"{v['rtf']:.4f}",
                    f"{v['cpu_rtf']:.3f}",
                )
            )
    out["latency"] = table(
        ["模型", "线程", "前端", "推理", "解码", "P50", "P95", "RTF", "CPU 秒/音频秒"], rows
    )
    q = read(BASE / "workers/summary.json")
    out["workers"] = table(
        ["进程 × 线程", "整批秒数", "吞吐", "五轮吞吐范围", "单条处理 P50 ms", "完成 P95 s"],
        [
            (
                f"{v['workers']} × {v['threads']}",
                f"{v['batch_s']:.2f}",
                f"{v['throughput']:.2f}",
                f"{v['lo']:.2f}–{v['hi']:.2f}",
                f"{v['p50_service_ms']:.1f}",
                f"{v['p95_completion_s']:.2f}",
            )
            for v in q.values()
        ],
    )
    extra = read(BASE / "dispatch/summary.json")
    rows = []
    for v in extra.values():
        a, b = (v["policies"][p] for p in ("random", "longest"))
        rows.append(
            (
                f"{v['workers']} × {v['threads']}",
                f"{a['seconds']:.3f}",
                f"{b['seconds']:.3f}",
                f"{v['saving_s']:+.3f}",
                f"{v['wins']}/7",
                f"{a['finish_gap_s']:.3f} → {b['finish_gap_s']:.3f}",
                f"{b['throughput']:.2f}",
            )
        )
    out["dispatch"] = table(
        ["进程 × 线程", "随机 s", "长音频优先 s", "配对节省 s", "更快轮数", "收尾差 s", "排序后吞吐"],
        rows,
    )
    return out


if __name__ == "__main__":
    for name, body in tables().items():
        print(name, body, sep="\n")
