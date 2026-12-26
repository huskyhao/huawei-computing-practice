"""Independent -j8 experiment. Only reorder make goals. Never change link or archive order."""
import argparse
import json
import os
from pathlib import Path
import random

from config import SEED,TOOLS
from corpus import sha
from monitor import run

ROOT=Path.cwd()
UNIT="lib/compress/zstd_lazy.o"


def design():
    rng=random.Random(SEED+8)
    groups=[(t,first) for t in TOOLS for first in (True,False)]
    for r in range(-1,5):
        rng.shuffle(groups)
        for slot,(tool,first) in enumerate(groups):
            yield dict(round=r,slot=slot,tool=tool,first=first,opt=3,jobs=8)


def main(pilot):
    data=ROOT/"measurements"
    identity=json.loads((data/"identity.json").read_text())["builds"]
    assert (ROOT/"private/timing").exists()
    assert len((data/"trace.jsonl").read_text().splitlines())==12
    if not pilot:
        assert len((data/"schedule_pilot.jsonl").read_text().splitlines())==4
    name="schedule_pilot" if pilot else "schedule"
    with (data/(name+".jsonl")).open("x") as out:
        for spec in design():
            if (spec["round"]==-1)!=pilot:
                continue
            t=spec["tool"]
            tag=f"{name}_r{spec['round']}_{spec['slot']}"
            folder=ROOT/"private"/tag
            expect=identity[t+"3"]
            folder.mkdir()
            for obj in expect["objects"]:
                (folder/obj).parent.mkdir(parents=True,exist_ok=True)
            goals=([UNIT] if spec["first"] else [])+["zstd"]
            cmd=["make","-rR","-f",ROOT/"scripts/timing.mk","-j8","TOOL="+t,"OPT=3",*goals]
            use=run(cmd,folder,ROOT/("logs/"+tag+".log"),"4-11",sample=False)
            cli=sha(folder/"zstd")
            lib=sha(folder/"libzstd.a")
            assert cli==expect["cli"] and lib==expect["lib"]
            tasks={}
            for obj in expect["objects"]:
                start,end,cpu,rss=map(int,(folder/(obj+".time")).read_text().split())
                tasks[obj]=dict(start=start,end=end,cpu_us=cpu,rss_kib=rss)
            offset=min(v["start"] for v in tasks.values())
            for v in tasks.values():
                v["start"]-=offset
                v["end"]-=offset
            print(json.dumps(dict(**spec,**use,goals=goals,objects=tasks,cli_sha256=cli,lib_sha256=lib),
                             separators=(",",":")),file=out,flush=True)
            print(tag,t,spec["first"],round(tasks[UNIT]["start"]/1e9,3),
                  round(use["wall_ns"]/1e9,3),max(tasks,key=lambda k:tasks[k]["end"]),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--pilot",action="store_true")
    main(parser.parse_args().pilot)
