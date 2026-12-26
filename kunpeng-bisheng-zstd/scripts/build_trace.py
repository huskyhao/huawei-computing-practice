"""Diagnose parallel scheduling without mixing instrumented jobs into clean-build statistics."""
from pathlib import Path
import json
import os
import subprocess as sp
import random

from config import SEED, NAMES
from corpus import sha
from monitor import run

ROOT=Path.cwd()


def trace_plan():
    rng=random.Random(SEED+4)
    order=NAMES.copy()
    for rnd in range(3):
        rng.shuffle(order)
        for slot,tag in enumerate(order):
            yield dict(round=rnd,slot=slot,tool=tag[:-1],opt=int(tag[-1]))


def main():
    data=ROOT/"measurements"
    identity=json.loads((data/"identity.json").read_text())
    timer=ROOT/"private/timing"
    assert not timer.exists()
    sp.run([os.environ["GCC"],"-B"+os.environ["BIN_DIR"]+"/","-O2","-fPIE",
            "-isystem",os.environ["GLIBC_INC"],"-c","scripts/timing.c","-o","private/timing.o"],check=True)
    # Link with the host's native GCC wrapper. This utility is outside the measured product.
    sp.run([os.environ["CORPUS_CC"],"private/timing.o","-o",timer],check=True)
    testdir=ROOT/"private/timing-check"
    testdir.mkdir()
    for tool in ("bs","gcc"):
        sub=testdir/tool
        sub.mkdir()
        run(["make","-rR","-f",ROOT/"scripts/timing.mk","TOOL="+tool,"OPT=3","probe"],sub,
            ROOT/f"logs/timing-{tool}.log","4",sample=False)
        assert (sub/"probe.o.time").is_file()
        assert b"front end" in sp.check_output([sub/"probe"])
    with (data/"trace.jsonl").open("x") as out:
        for spec in trace_plan():
            tag=spec["tool"]+str(spec["opt"])
            name="diag_"+str(spec["round"])+"_"+tag
            base=ROOT/"private"/name
            base.mkdir()
            for obj in identity["builds"][tag]["objects"]:
                (base/obj).parent.mkdir(parents=True,exist_ok=True)
            cmd=["make","-rR","-f",ROOT/"scripts/timing.mk","-j8","TOOL="+spec["tool"],
                 "OPT="+str(spec["opt"]),"zstd"]
            use=run(cmd,base,ROOT/f"logs/{name}.log","4-11",sample=False)
            assert sha(base/"zstd")==identity["builds"][tag]["cli"]
            assert sha(base/"libzstd.a")==identity["builds"][tag]["lib"]
            objects={}
            for path in sorted(base.rglob("*.o.time")):
                start,end,cpu,rss=map(int,path.read_text().split())
                objects[path.relative_to(base).as_posix()[:-5]]=dict(start=start,end=end,cpu_us=cpu,rss_kib=rss)
            assert sorted(objects)==identity["builds"][tag]["objects"]
            first=min(rec["start"] for rec in objects.values())
            for obj,rec in objects.items():
                rec["start"]-=first
                rec["end"]-=first
            last=max(objects,key=lambda obj:objects[obj]["end"])
            print(json.dumps(dict(**spec,**use,objects=objects,cli_sha256=sha(base/"zstd")),
                             separators=(",",":")),file=out,flush=True)
            print(name,last,round(objects[last]["end"]/1e9,3),flush=True)


if __name__=="__main__":
    main()
