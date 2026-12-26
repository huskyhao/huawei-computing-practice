"""Separate follow-up. Balance which compiler runs first using symmetric groups of four."""
import argparse
import json
from pathlib import Path
import random
import tempfile

CASES = (("source","mem",4), ("source","file",8),
         ("source","file",16), ("objects","mem",1))
N = 8
SEED = 516711


def plan(pilot):
    rng = random.Random(SEED)
    starts = {case:rng.sample(["gcc","bs"]*(N//2), N) for case in CASES}
    index = 0
    for rnd in ([-2] if pilot else range(-1,N)):
        cells = list(CASES)
        rng.shuffle(cells)
        for slot, case in enumerate(cells):
            corpus, path, n = case
            first = starts[case][rnd]
            second = "bs" if first=="gcc" else "gcc"
            for pos, name in enumerate((first,second,second,first)):
                yield dict(corpus=corpus, opt=3, action="compress", workers=n, path=path,
                           round=rnd, slot=slot, index=index, tool=name, pos=pos, warm=rnd<0)
                index += 1


def execute(pilot):
    from bench import ROOT, sha, trial
    base=ROOT/"private/build"
    data=ROOT/"measurements"
    def read(key):
        return json.loads((data/(key+".json")).read_text("utf8"))
    identity=read("identity")["builds"]
    sizes=read("corpus")
    ref=read("check_build")
    assert ref["passed"]
    for t in ("gcc3","bs3"):
        for f,k in (("mem","mem"),("zstd","cli"),("libzstd.a","lib")):
            assert sha(base/t/f)==identity[t][k]
    for c,v in sizes.items():
        assert sha(ROOT/"corpus"/v["tar"])==v["sha256"]
        assert sha(base/(c+".zst"))==ref["streams"][c]["sha256"]
    if not pilot:
        test = [json.loads(line) for line in (data/"sequence_pilot.jsonl").read_text().splitlines()]
        for row, spec in zip(test,plan(True),strict=True):
            assert all(row[k]==v for k,v in spec.items()) and row["verified"] and row["rc"]==0
    label="sequence_pilot" if pilot else "sequence"
    logs=ROOT/"logs"/label
    logs.mkdir()
    with tempfile.TemporaryDirectory(dir=base) as tmp, (data/(label+".jsonl")).open("x") as dst:
        for spec in plan(pilot):
            log=logs/("%03d.log"%spec["index"])
            row=trial(spec,base,log,Path(tmp),sizes,ref)
            assert row["verified"] and row["rc"]==0
            if spec["path"]=="mem":
                assert row["iterations"]==1 and row["version"]==10507
            print(json.dumps(row,separators=(",",":")),file=dst,flush=True)
            if (spec["index"]+1)%(4*len(CASES))==0:
                print(label, "round",spec["round"],"verified",spec["index"]+1,flush=True)


def verified():
    import records as r
    info=r.corpora()
    streams,cross=r.checks("build",info)
    for pilot in (True,False):
        rows=r.lines("sequence_pilot" if pilot else "sequence")
        for row,spec in zip(rows,plan(pilot),strict=True):
            r.portion(row,spec)
            c=row["corpus"]
            r.outcome(row,info[c],streams[c],cross,"runtime")
    keep=[row for row in rows if not row["warm"]]
    assert len(keep)==len(CASES)*N*4
    return keep


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=("pilot","run","verify"))
    args=parser.parse_args()
    if args.stage=="verify":
        print("PASS",len(verified()),"requests in counterbalanced groups")
    else:
        execute(args.stage=="pilot")
