"""Verify pilot outputs without running inference again."""
import sys
import json
from pathlib import Path
import numpy as np
from PIL import Image
from plan import plan, PADS
from fetch import digest


def main(path):
    for i,block in enumerate(plan("pilot")):
        raw=json.loads((path/f"block{i:03d}.json").read_text())
        assert block==raw["order"]
        for s in raw["steps"]:
            if s["warm"]:
                continue
            key="full" if s["whole"] else str(s["pad"])
            p=path/("images/%s_%s_%s.png"%(block["backend"],key,s["name"]))
            assert digest(p)==s["sha256"]
    for name in ["board","photo05","photo19"]:
        for key in ("full",*PADS):
            a,b=[np.asarray(Image.open(path/f"images/{backend}_{key}_{name}.png"),dtype=np.int16)
                 for backend in ("cpu","npu")]
            d=np.abs(a-b)
            print(name,key,round(float(d.mean()),5),int(d.max()))
            assert d.mean()<2 and a.shape==b.shape==((960,1280,3) if name=="board" else (768,1024,3))
    print("PASS 15 CPU/NPU pairs")


if __name__=="__main__":
    main(Path(sys.argv[1]))
