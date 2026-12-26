"""Copy a clean, minimal working set. Never mix new measurements with the published ones."""
import argparse
import json
from pathlib import Path
import shutil

from fetch import ROOT, digest


def prepare(dest, deploy, full):
    files = [Path("scripts")/p.name for p in sorted((ROOT/"scripts").glob("*"))
             if p.suffix in {".py",".sh"}]
    files.extend(map(Path, ("requirements-board.txt","requirements-cann.txt","assets/input.png")))
    if deploy:
        ref = json.loads((ROOT/"measurements/export.json").read_text())
        for name, key in (("x4.onnx","onnx"),("torch.npy","torch"),("rgb.npy","rgb")):
            p = Path("models")/name
            if digest(ROOT/p) != ref[key+"_sha256"]:
                raise ValueError(name)
            files.append(p)
        files.append(Path("measurements/export.json"))
    else:
        files.extend(map(Path, ("requirements-export.txt","requirements-analysis.txt")))
    if full:
        files.extend(map(Path, ("assets/reference.png","measurements/prepared.json","measurements/photos.json")))
        manifest=json.loads((ROOT/"measurements/prepared.json").read_text())
        for name, info in manifest.items():
            p=Path("assets/photos")/(name+".png")
            if digest(ROOT/p)!=info["lr"]:
                raise ValueError(name)
            files.append(p)
        assert len(manifest)==24
    for p in files:
        if not (ROOT/p).is_file():
            raise FileNotFoundError(p)
    dest.mkdir(parents=True, exist_ok=False)
    for p in files:
        (dest/p).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(ROOT/p,dest/p)
    print("OK",len(files),"files in",dest)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("new_folder",type=Path)
    cli.add_argument("--deploy",action="store_true",help="package exported ONNX and reference tensors")
    cli.add_argument("--full",action="store_true",help="also include the full benchmark input set")
    args=cli.parse_args()
    prepare(args.new_folder,args.deploy,args.full)
