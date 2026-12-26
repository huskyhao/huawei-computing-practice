"""Exercise the upstream test programs and cross-decode every CLI configuration."""
import argparse
from pathlib import Path
import json
import subprocess as sp
import tempfile

from config import NAMES, SETS, WORKERS, affinity
from corpus import sha

ROOT=Path.cwd()


def cli_options(n):
    return ["-3","--single-thread"] if n==0 else ["-3",f"-T{n}","-B1M"]


def run(cmd,log,cores="4-11"):
    argv=["numactl","--physcpubind="+cores,"--membind=0","nice","-n","10",*map(str,cmd)]
    print(" ".join(argv),file=log,flush=True)
    sp.run(argv,stdout=log,stderr=sp.STDOUT,check=True)


def main(stage):
    base=ROOT/"private"/stage
    original=json.loads((ROOT/"measurements/corpus.json").read_text())
    info=dict(tests=[],cross=[],streams={},passed=False)
    with (ROOT/f"logs/check_{stage}.log").open("x") as log, tempfile.TemporaryDirectory(dir=base) as temp:
        tmp=Path(temp)
        for name in NAMES:
            for exe,opts in (("fuzzer",["--no-big-tests","--no-long-tests"]),("zstreamtest",["--no-big-tests"])):
                cmd=[base/name/exe,"-s317","-i32",*opts]
                run(cmd,log)
                info["tests"].append(dict(build=name,test=exe,rc=0,args=cmd[1:]))
            print("tests passed",name,flush=True)
        for corpus in SETS:
            tar=ROOT/f"corpus/{corpus}.tar"
            expected=original[corpus]["sha256"]
            assert sha(tar)==expected
            fixed=base/(corpus+".zst")
            run([base/"gcc3/zstd","-q",*cli_options(0),tar,"-o",fixed],log,"4")
            info["streams"][corpus]=dict(bytes=fixed.stat().st_size,sha256=sha(fixed),producer="gcc3")
            for name in NAMES:
                exe=base/name/"zstd"
                peer=("bs" if name.startswith("gcc") else "gcc")+name[-1]
                other=base/peer/"zstd"
                run([exe,"--single-thread","-qt",fixed],log,"4")
                for n in (WORKERS if name.endswith("3") else (0,8)):
                    z=tmp/"archive.zst"
                    restored=tmp/"restored.tar"
                    run([exe,"-qf",*cli_options(n),tar,"-o",z],log,affinity(n))
                    run([exe,"-qt","--single-thread",z],log,"4")
                    run([other,"-qdf","--single-thread",z,"-o",restored],log,"4")
                    run(["cmp",tar,restored],log,"4")
                    assert sha(restored)==expected
                    info["cross"].append(dict(corpus=corpus,build=name,decoder=peer,workers=n,rc=0,
                                               bytes=z.stat().st_size,sha256=sha(z),restored=expected))
                print("cross passed",corpus,name,flush=True)
    info["passed"]=True
    with (ROOT/f"measurements/check_{stage}.json").open("x") as f:
        print(json.dumps(info,indent=2),file=f)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["pilot","build"])
    main(parser.parse_args().stage)
