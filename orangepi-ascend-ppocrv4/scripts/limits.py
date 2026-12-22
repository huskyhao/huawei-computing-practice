"""Independent, untimed CTC stress test. The formal timing corpus is never modified."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import json
from random import Random

from fetch import MODEL, ROOT, SHA, digest
from plan import edits, WIDTHS

MODES = [(b,w) for b in ("cpu1","npu") for w in WIDTHS]
FOLDER = ROOT/"fields"


def fields():
    rng = Random(8702)
    for length in (12,16,20,24):
        for j in range(8):
            digits = []
            for t in range(length-2):
                if j >= 4 and t % 4 == 1:
                    digits.append(digits[-1])
                else:
                    digits.append(rng.choice([c for c in "0123456789" if not digits or digits[-1] != c]))
            yield f"f{length}_{j}", "单号"+"".join(digits)


def minimum(text):
    return len(text) + sum(left == right for left,right in zip(text,text[1:]))


def render_fields():
    from PIL import ImageFont
    import corpus
    font_path = ROOT/"models"/corpus.FONT
    assert digest(font_path) == corpus.SHA
    font = ImageFont.truetype(str(font_path),36,layout_engine=ImageFont.Layout.BASIC)
    FOLDER.mkdir()
    for key,text in fields():
        image = corpus.render(text,font,"clean")
        image.save(FOLDER/(key+".png"))


def run(output):
    from PIL import Image
    from device import OM, init_device
    from bench import CPU, recognize
    build = json.loads((ROOT/"measurements/build.json").read_text())
    assert digest(MODEL) == SHA
    with ExitStack() as stack:
        hardware = init_device(stack)
        cpu = CPU(1)
        chars = cpu.session.get_modelmeta().custom_metadata_map["character"].split("\n")
        abc = [""] + chars + [" "]
        models = {}
        for w in WIDTHS:
            assert digest(ROOT/f"models/rec{w}.om") == build["models"][str(w)]["sha256"]
            models[w] = OM(stack,w)
        rows = []
        used = {}
        for key,label in fields():
            path = FOLDER/(key+".png")
            with Image.open(path) as src:
                im = src.convert("RGB")
            for b,w in MODES:
                engine = models[w] if b == "npu" else cpu
                text, _, ids, _ = recognize(engine,im,w,abc,b=="npu")
                used.update({str(i):abc[i] for i in ids})
                rows.append(dict(id=key, backend=b, width=w, label=label, text=text,
                                 steps=minimum(label), path=ids, errors=edits(label,text),
                                 size=im.size, sha256=digest(path)))
    with output.open("x",encoding="utf-8") as f:
        json.dump(dict(**hardware, used=used, checks=rows), f, indent=2, ensure_ascii=False)
        f.write("\n")


def check(path):
    obj = json.loads(path.read_text(encoding="utf-8"))
    assert obj["soc"] == "Ascend310B1" and obj["run_mode"] == 0
    seq = [(k,t,b,w) for k,t in fields() for b,w in MODES]
    assert len(set(t for _,t in fields())) == 32
    stats = {}
    for row,(k,label,b,w) in zip(obj["checks"],seq,strict=True):
        assert (row["id"],row["label"],row["backend"],row["width"]) == (k,label,b,w)
        assert row["sha256"] == digest(FOLDER/(k+".png"))
        ids = row["path"]
        assert len(ids) == w//8 and all(0 <= i < 6625 for i in ids)
        text = "".join(obj["used"][str(t)] for j,t in enumerate(ids) if t and (not j or ids[j-1]!=t))
        assert text == row["text"] and edits(label,text) == row["errors"]
        assert minimum(label) == row["steps"] and minimum(text) <= len(ids)
        rec = stats.setdefault((len(label),b,w), [0,0,0])
        rec[0] += int(label == text)
        rec[1] += int(row["steps"] > len(ids))
        rec[2] += row["errors"]
    lines = ["| 标注长度 | 宽 160 理论上无法完整输出 | CPU 宽 160 | NPU 宽 160 | CPU 宽 320 | NPU 宽 320 |",
             "| ---: | ---: | ---: | ---: | ---: | ---: |"]
    for n in (12,16,20,24):
        counts = [stats[n,"npu",160][1]]+[stats[n,b,w][0] for w in WIDTHS for b in ("cpu1","npu")]
        lines.append(f"| {n} | "+" | ".join(f"{c}/8" for c in counts)+" |")
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--render", action="store_true")
    p.add_argument("--run", action="store_true")
    p.add_argument("--article", action="store_true")
    p.add_argument("--out", type=Path, default=ROOT/"measurements/fields.json")
    args = p.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if args.render:
        render_fields()
    else:
        if args.run:
            run(args.out)
        table = check(args.out)
        print(table)
        if args.article:
            assert table in (ROOT/"blog.md").read_text(encoding="utf-8")
