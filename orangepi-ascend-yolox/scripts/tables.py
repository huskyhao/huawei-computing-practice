"""Markdown tables derived from checked results. Run in a project directory."""

from plan import ROOT, VARIANTS, read

DATA = ROOT / "measurements"


def table(head, rows, text_columns=1):
    def line(cols):
        return "| " + " | ".join(str(x) for x in cols) + " |"

    align = ["---" if k < text_columns else "---:" for k in range(len(head))]
    return "\n".join([line(head), line(align), *(line(x) for x in rows)])


def tables():
    env = read(DATA / "environment.json")
    pkg = env["packages"]
    result = {}
    result["environment"] = table(
        ["项目", "实测配置"],
        [
            ("开发板与芯片", "Orange Pi AIpro 20T，Ascend310B1，设备 0"),
            ("系统与内核", f"{env['os']}，Linux {env['kernel']}，{env['arch']}"),
            (
                "CPU 与内存",
                f"{env['cpus']} 个逻辑 CPU，进程可用 0–2，系统内存 {env['memory_kib'] / 2**20:.2f} GiB",
            ),
            ("昇腾工具链", f"CANN {env['cann']}，ATC、pyACL，npu-smi {env['npu_smi']}"),
            ("运行环境", f"Python {env['python']}，glibc {env['glibc']}，ONNX {pkg['onnx']}"),
            (
                "CPU 推理和图像处理",
                f"ONNX Runtime {pkg['onnxruntime']}，OpenCV {pkg['opencv-python-headless']}，NumPy {pkg['numpy']}",
            ),
            ("检测模型", "官方 YOLOX 0.1.1rc0，Nano 与 Tiny，ONNX opset 11"),
        ],
        2,
    )
    builds = []
    for name in VARIANTS:
        b = read(DATA / f"build_{name}.json")
        builds.append(
            (
                name.title(),
                b["node_types"]["Conv"],
                b["grouped_conv"],
                f"{b['onnx_bytes'] / 2**20:.2f}",
                f"{b['om_bytes'] / 2**20:.2f}",
                f"{b['compile_ns'] / 1e9:.2f}",
            )
        )
    result["build"] = table(
        ["模型", "Conv 节点", "其中分组卷积", "ONNX（MiB）", "OM（MiB）", "编译（秒）"], builds
    )
    q = read(DATA / "quality/summary.json")
    t = read(DATA / "formal/summary.json")
    run = read(DATA / "formal/run.json")
    acc, lat, gate = [], [], []
    for m in VARIANTS:
        for route, label in [("cpu3", "CPU 3 线程"), ("npu", "NPU")]:
            vals = q["models"][m + "_" + route]
            op = vals["0.30/0.50"]
            acc.append(
                (
                    m.title(),
                    label,
                    op["tp"],
                    op["fp"],
                    op["fn"],
                    op["ignored"],
                    f"{op['precision']:.2%}",
                    f"{op['recall']:.2%}",
                    f"{vals['0.30/0.75']['recall']:.2%}",
                )
            )
        for route, label in [("cpu1", "CPU 1 线程"), ("cpu3", "CPU 3 线程"), ("npu", "NPU")]:
            key = m + "_" + route
            desc = t["configs"][key]
            lat.append(
                (
                    m.title(),
                    label,
                    f"{run['engines'][key]['ready_ns'] / 1e6:.1f}",
                    *(f"{desc[k]:.2f}" for k in ("infer_p50_ms", "p50_ms", "p95_ms", "serial_fps")),
                )
            )
        dense = t["configs"][m + "_npu_dense"]
        fast = t["configs"][m + "_npu"]
        delta = t["comparisons"][m]
        gate.append(
            (
                m.title(),
                f"{q['conversion'][m]['avg_gated']:.1f}",
                f"{dense['post_p50_ms']:.3f}",
                f"{fast['post_p50_ms']:.3f}",
                f"{delta['paired_post_saving_ms']:.3f}",
                f"{delta['paired_total_saving_ms']:.3f}",
                f"{delta['total_wins']}/{fast['n']}",
            )
        )
    result["quality"] = table(
        ["模型", "路径", "命中", "误检", "漏检", "忽略", "查准率@0.50", "召回率@0.50", "召回率@0.75"],
        acc,
        2,
    )
    result["latency"] = table(
        ["模型", "路径", "就绪 ms", "调用 P50 ms", "整图 P50 ms", "整图 P95 ms", "张/秒"], lat, 2
    )
    result["gate"] = table(
        ["模型", "筛后候选/图", "全算 P50", "早筛 P50", "后处理节省", "整图节省", "整图更快次数"], gate
    )
    return result


if __name__ == "__main__":
    for name, body in tables().items():
        print(name, body, sep="\n")
