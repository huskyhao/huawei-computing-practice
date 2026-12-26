"""Separate paired in-memory API test. Capture and cross-decode pilot streams outside timing."""
import argparse
import json
from pathlib import Path
import random
import tempfile

from bench import verify_stream
from config import SEED, SETS, TOOLS, affinity
from corpus import sha
from monitor import run

ROOT=Path.cwd()


def design():
    rng=random.Random(SEED+5)
    blocks=[(c,w) for c in SETS for w in (0,16)]
    variants=[(t,api) for t in TOOLS for api in ("bulk","stream")]
    index=0
    for r in range(-1,7):
        rng.shuffle(blocks)
        for slot,(corpus,n) in enumerate(blocks):
            rng.shuffle(variants)
            for pos,(t,api) in enumerate(variants):
                yield dict(round=r,index=index,warm=r<0,slot=slot,pos=pos,corpus=corpus,workers=n,
                           tool=t,api=api,action="compress",path=api,opt=3)
                index+=1


def main(pilot):
    data=ROOT/"measurements"
    base=ROOT/"private"
    sizes=json.loads((data/"corpus.json").read_text())
    checks=json.loads((data/"check_build.json").read_text())
    assert checks["passed"]
    for c in SETS:
        assert sha(ROOT/f"corpus/{c}.tar")==sizes[c]["sha256"]
    if not pilot:
        pre=[json.loads(s) for s in (data/"api_pilot.jsonl").read_text().splitlines()]
        assert len(pre)==16 and all(r["verified"] for r in pre)
    name="api_pilot" if pilot else "api"
    logs=ROOT/"logs"/name
    logs.mkdir()
    with tempfile.TemporaryDirectory(dir=base) as tmp, (data/(name+".jsonl")).open("x") as out:
        for spec in design():
            if pilot and not spec["warm"]:
                break
            t,n,c=spec["tool"],spec["workers"],spec["corpus"]
            src=ROOT/f"corpus/{c}.tar"
            exe=base/"api"/(t+"3")
            dump=Path(tmp)/"stream.zst"
            argv=[exe,src,spec["api"],str(n)]+([dump] if pilot else [])
            log=logs/f"{spec['index']:04d}.log"
            usage=run(argv,ROOT,log,affinity(n))
            values=json.loads(log.read_text().splitlines()[-1])
            assert values["verified"] and values["bytes"]==sizes[c]["bytes"]
            record=dict(**spec,**usage,**values,exe_sha256=sha(exe),driver_sha256=sha(base/"api.o"))
            if pilot:
                peer="bs3" if t=="gcc" else "gcc3"
                verify_stream(base/"build"/peer/"zstd",dump,src)
                assert dump.stat().st_size==record["compressed"]
                match,=[r for r in checks["cross"] if (r["corpus"],r["workers"],r["build"])==(c,n,t+"3")]
                record["sha256"]=sha(dump)
                record["matches_cli"]=record["sha256"]==match["sha256"]
                dump.unlink()
            print(json.dumps(record,separators=(",",":")),file=out,flush=True)
            if (spec["index"]+1)%16==0:
                print(name,spec["index"]+1,"passed",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--pilot",action="store_true")
    main(parser.parse_args().pilot)
