"""Additional verification when source archives and normalized tars are present."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import tarfile

from corpus import release_files,sha
from records import ROOT,corpora,lines,load

PINS={
    "Python-3.13.5.tar.xz":"93e583f243454e6e9e4588ca2c2662206ad961659863277afcdb96801647d640",
    "zstd-1.5.7.tar.gz":"eb33e51f49a15e023950cd7825ca74a4a2b43db8354825ac24fc1b7ee09e6fa3",
    "primary.xml.gz":"84acd61384f614578e9898b4fc40c82a02b9e338c93f29f37078a6219439ee0d",
    "BiShengCompiler-4.2.0-1.aarch64.rpm":"65f11a45d346967ca48514a496bdfeadc77c0346a0db96fc12d9040d0a4027aa"
}


def validate(downloads,complete):
    info=corpora()
    for f,expected in PINS.items():
        if complete or not f.endswith(".rpm"):
            assert sha(downloads/f)==expected,f
    with gzip.open(downloads/"primary.xml.gz","rt",encoding="utf8") as f:
        buf=f.read()
    checksum=PINS["BiShengCompiler-4.2.0-1.aarch64.rpm"]
    a=buf.index(checksum)
    entry=buf[buf.rfind("<package ",0,a):buf.index("</package>",a)]
    assert "BiShengCompiler-4.2.0-1.aarch64.rpm" in entry and "<rpm:license>MIT</rpm:license>" in entry
    z=release_files(downloads/"zstd-1.5.7.tar.gz","zstd-1.5.7")
    target=load("identity")["builds"]["gcc2"]["objects"]
    assert len(target)==41 and all(obj[:-1]+"c" in z for obj in target)
    if complete:
        for name,(size,digest) in z.items():
            path=downloads/"zstd-1.5.7"/name
            assert path.stat().st_size==size and sha(path)==digest
    p=release_files(downloads/"Python-3.13.5.tar.xz","Python-3.13.5")
    assert p=={name:(size,digest) for name,size,digest in lines("source")}
    result=dict(pins=PINS,zstd_files=len(z),units=len(target),cpython_files=len(p),tars={})
    for name,item in info.items():
        manifest=[]
        path=ROOT/"corpus"/item["tar"]
        assert sha(path)==item["sha256"]
        with tarfile.open(path,"r|") as archive:
            for entry in archive:
                assert entry.isfile() and entry.uid==entry.gid==entry.mtime==0 and entry.mode==0o644
                assert not entry.uname and not entry.gname
                with archive.extractfile(entry) as f:
                    raw=f.read()
                if name=="objects":
                    assert raw[:4]==b"\x7fELF" and raw[16:20]==b"\x01\x00\xb7\x00"
                manifest.append([entry.name,entry.size,hashlib.sha256(raw).hexdigest()])
        assert manifest==lines(name) and len(manifest)==item["files"]
        result["tars"][name]=dict(files=len(manifest),sha256=sha(path))
    return result


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    parser=argparse.ArgumentParser()
    parser.add_argument("--downloads",type=Path,default=ROOT/"downloads")
    parser.add_argument("--portable",action="store_true",help="skip RPM and extracted Zstandard tree")
    parser.add_argument("--save",action="store_true")
    args=parser.parse_args()
    assert not(args.portable and args.save)
    r=validate(args.downloads,not args.portable)
    if args.save:
        with (ROOT/"measurements/archives.json").open("x") as f:
            print(json.dumps(r,indent=2),file=f)
    else:
        assert r==load("archives")
    print("PASS",r["zstd_files"],"Zstd files,",r["cpython_files"],"CPython files,",r["tars"]["objects"]["files"],"objects")
