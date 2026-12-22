"""Recognize RGB line crops with the two resident OMs. One JSON object per line."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path

import onnx
from PIL import Image

from bench import recognize
from device import init_device, OM
from fetch import digest, MODEL, ROOT, SHA
from plan import WIDTHS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", type=Path)
    parser.add_argument("--width", choices=("auto", "160", "320"), default="auto")
    args = parser.parse_args()
    build = json.loads((ROOT/"measurements/build.json").read_text())
    assert digest(MODEL) == SHA == build["onnx_sha256"]
    meta = onnx.load(MODEL).metadata_props
    alphabet = [""] + next(p.value for p in meta if p.key == "character").split("\n") + [" "]
    assert len(alphabet) == 6625
    with ExitStack() as stack:
        init_device(stack)
        engines = {}
        for w in WIDTHS:
            expected = build["models"][str(w)]["sha256"]
            assert digest(ROOT/f"models/rec{w}.om") == expected
            engines[w] = OM(stack, w)
        for path in args.images:
            with Image.open(path) as raw:
                im = raw.convert("RGB")
            fit = (48*im.width+im.height-1)//im.height
            w = (160 if fit <= 160 else 320) if args.width == "auto" else int(args.width)
            text, _, _, _ = recognize(engines[w], im, w, alphabet, True)
            print(json.dumps(dict(image=path.name, width=w, text=text), ensure_ascii=False))


if __name__ == "__main__":
    main()
