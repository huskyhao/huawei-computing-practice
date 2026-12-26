"""Run the reusable directory example using the two measured CLI executables."""
import argparse
import json
import os
from pathlib import Path
import subprocess as sp
from corpus import sha


def run(source,out):
    assert (source/"lib/zstd.h").is_file() and not out.exists()
    exe=[Path("private/build")/k/"zstd" for k in ("bs3","gcc3")]
    env=dict(os.environ,ENCODER=str(exe[0]),DECODER=str(exe[1]))
    with Path("logs/roundtrip.log").open("x") as f:
        sp.run(["numactl","--physcpubind=4-14","--membind=0","nice","-n","10",
                "bash","scripts/roundtrip.sh",source,out],check=True,stdout=f,stderr=sp.STDOUT,env=env)
    before={p.relative_to(source).as_posix():sha(p) for p in source.rglob("*") if p.is_file() and not p.is_symlink()}
    tree=out/"files"
    after={p.relative_to(tree).as_posix():sha(p) for p in tree.rglob("*") if p.is_file() and not p.is_symlink()}
    assert before==after and sha(out/"src.tar")==sha(out/"restore.tar")
    data=dict(encoder="bs3",decoder="gcc3",encoder_sha256=sha(exe[0]),decoder_sha256=sha(exe[1]),
              verified_files=len(before),rc=0,tar_bytes=(out/"src.tar").stat().st_size,
              compressed_bytes=(out/"src.tar.zst").stat().st_size,
              sha256={name:sha(out/name) for name in ("src.tar","restore.tar","src.tar.zst")})
    with Path("measurements/roundtrip.json").open("x") as f:
        print(json.dumps(data,indent=2),file=f)
    print("PASS",len(before),"files, tar and restored tar",data["sha256"]["src.tar"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,default=Path("downloads/zstd-1.5.7"))
    args=parser.parse_args()
    run(args.source,Path("private/roundtrip"))
