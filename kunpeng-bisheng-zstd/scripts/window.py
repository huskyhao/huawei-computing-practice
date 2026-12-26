"""One A/B change: can libzstd retain a reference into the original input?
Same immutable memory, growing byte count, separate timing and dispatch runs."""
import argparse
import json
from pathlib import Path
import random
import tempfile

from bench import verify_stream
from config import SEED, SETS, TOOLS
from corpus import sha
from monitor import run

ROOT=Path.cwd()
DATA=ROOT/"measurements"
BASE=ROOT/"private"


def plan(kind):
    rng=random.Random(SEED+(6 if kind=="window" else 7))
    groups=list(SETS)
    variants=[(t,b) for t in TOOLS for b in (False,True)]
    i=0
    for rnd in range(-1,7 if kind=="window" else 3):
        rng.shuffle(groups)
        for slot,c in enumerate(groups):
            rng.shuffle(variants)
            for pos,(t,b) in enumerate(variants):
                yield dict(index=i,round=rnd,warm=rnd<0,slot=slot,pos=pos,corpus=c,tool=t,
                           path="stable" if b else "buffered",opt=3,action="compress",workers=0)
                i+=1


def main(kind,pilot):
    name=kind+("_pilot" if pilot else "")
    info=json.loads((DATA/"corpus.json").read_text())
    runs=list(map(json.loads,(DATA/"api_pilot.jsonl").read_text().splitlines()))
    assert len(runs)==16 and all(r["verified"] for r in runs)
    identity=json.loads((DATA/"identity.json").read_text())["builds"]
    for c in SETS:
        assert sha(ROOT/"corpus"/(c+".tar"))==info[c]["sha256"]
    for t in TOOLS:
        lib=BASE/"build"/(t+"3")/"libzstd.a"
        assert sha(lib)==identity[t+"3"]["lib"]
    if not pilot:
        pre=list(map(json.loads,(DATA/(name+"_pilot.jsonl")).read_text().splitlines()))
        assert len(pre)==8 and all(m["verified"] for m in pre)
    log=ROOT/"logs"/name
    log.mkdir()
    with tempfile.TemporaryDirectory(dir=BASE) as temp, (DATA/(name+".jsonl")).open("x") as out:
        for s in plan(kind):
            if pilot and not s["warm"]:
                break
            c,t=s["corpus"],s["tool"]
            raw=ROOT/"corpus"/(c+".tar")
            exe=BASE/kind/(t+"3")
            stable=s["path"]=="stable"
            frame=Path(temp)/"test.zst"
            logfile=log/(str(s["index"])+".log")
            use=run([exe,raw,str(int(stable)),frame],ROOT,logfile,"4")
            assert use["threads"]==1
            rows=logfile.read_text().splitlines()
            size=json.loads(rows[-1])
            assert size["verified"] and size["bytes"]==info[c]["bytes"]
            assert size["compressed"]==frame.stat().st_size and size["step"]==131072
            digest=sha(frame)
            matched=sorted(r["api"] for r in runs if r["tool"]==t and r["corpus"]==c and
                           r["workers"]==0 and r["sha256"]==digest)
            assert matched==["stream"] or stable
            if pilot:
                peer=BASE/"build"/("gcc3" if t=="bs" else "bs3")/"zstd"
                verify_stream(peer,frame,raw)
            rec=dict(**s,**use,**size,sha256=digest,matches=matched,exe_sha256=sha(exe),
                     object_sha256=sha(BASE/("window.o" if kind=="window" else "marked.o")))
            if kind=="dispatch":
                blocks=json.loads(rows[-2])
                events=json.loads(rows[-3])
                assert events["enabled_ns"]>=events["running_ns"]>0
                assert blocks["ext_bytes"]+blocks["plain_bytes"]<=size["bytes"]
                rec.update(blocks=blocks,events=events)
            print(json.dumps(rec,separators=(",",":")),file=out,flush=True)
            frame.unlink()
            if (s["index"]+1)%8==0:
                print(name,s["round"],"passed",s["index"]+1,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("kind",choices=["window","dispatch"])
    parser.add_argument("--pilot",action="store_true")
    args=parser.parse_args()
    main(args.kind,args.pilot)
