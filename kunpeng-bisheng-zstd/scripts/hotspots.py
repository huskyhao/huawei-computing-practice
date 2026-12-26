"""Sample only this process on one CPU. Publish aggregate relative offsets, no runtime addresses."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess as sp

from config import SETS, TOOLS
from corpus import sha
from monitor import run

ROOT=Path.cwd()
BASE=ROOT/"private/build"
LOG=ROOT/"logs/hotspots"
DATA=ROOT/"measurements"


@lru_cache(None)
def disassemble(exe):
    nm=sp.check_output(["nm","-nS","--defined-only",exe],text=True)
    assert re.search(r"^0+ R __executable_start$",nm,re.M)
    symbols=[]
    for row in nm.splitlines():
        line=row.split()
        if len(line)!=4 or line[2] not in ("t","T","w","W"):
            continue
        start,size=int(line[0],16),int(line[1],16)
        if size:
            symbols.append((start,size,line[3]))
    symbols.sort()
    dump=sp.check_output(["objdump","-d","--no-show-raw-insn",exe],text=True)
    (LOG/(exe.parent.name+".dis")).write_text(dump)
    code={}
    for row in dump.splitlines():
        match=re.match(r"^\s*([a-f0-9]+):\s+(\S+)(?:\s+(.*))?",row)
        if match:
            address,op,args=match.groups()
            code[int(address,16)]=(op,args or "")
    return [s[0] for s in symbols],symbols,code


def summarize(exe,pcs):
    starts,meta,code=disassemble(exe)
    hist=defaultdict(Counter)
    missing=0
    for pc in pcs:
        i=bisect_right(starts,pc)-1
        if i<0 or pc>=starts[i]+meta[i][1] or pc not in code:
            missing+=1
            continue
        hist[i][pc-starts[i]]+=1
    records=[]
    for i,hits in hist.items():
        start,size,name=meta[i]
        ops=Counter()
        for addr in range(start,start+size,4):
            if addr in code:
                ops[code[addr][0]]+=1
        top=sorted(hits.items(),key=lambda x:(-x[1],x[0]))[:8]
        samples=[[delta,count,code[start+delta][0]] for delta,count in top]
        records.append(dict(symbol=name,size=size,count=sum(hits.values()),top=samples,
                            static_mnemonics=dict(sorted(ops.items())),
                            offsets=sorted(hits.items())))
    return dict(unmapped=missing,functions=sorted(records,key=lambda d:(-d["count"],d["symbol"])))


def profile():
    checks=json.loads((DATA/"check_build.json").read_text())
    sizes=json.loads((DATA/"corpus.json").read_text())
    assert checks["passed"]
    selected={r["tool"]:r for r in map(json.loads,(DATA/"clean_build.jsonl").read_text().splitlines())
              if r["opt"]==3 and "mem_sha256" in r}
    LOG.mkdir()
    for i,corpus in enumerate(SETS):
        raw=ROOT/f"corpus/{corpus}.tar"
        stream=BASE/(corpus+".zst")
        assert sha(raw)==sizes[corpus]["sha256"] and sha(stream)==checks["streams"][corpus]["sha256"]
        for j,action in enumerate(("compress","decompress")):
            for tool in (TOOLS if (i+j)%2==0 else TOOLS[::-1]):
                exe=BASE/(tool+"3")/"mem"
                assert sha(exe)==selected[tool]["mem_sha256"]
                key=f"{corpus}_{action}_{tool}"
                usage=run([exe,action,raw,stream,"0",LOG/(key+".pc")],ROOT,LOG/(key+".log"),"4")
                assert usage["threads"]==1
                print("sampled",key,round(usage["wall_ns"]/1e9,2),flush=True)


def analyze():
    records=[]
    for file in sorted(LOG.glob("*.pc")):
        corpus,action,tool=file.stem.split("_")
        exe=BASE/(tool+"3")/"mem"
        record=json.loads(file.with_suffix(".log").read_text().splitlines()[-1])
        pcs=[int(s,16) for s in file.read_text().splitlines()]
        assert record["verified"] and record["samples"]==len(pcs)>500 and record["ns"]>=10**10
        report=summarize(exe,pcs)
        assert sum(r["count"] for r in report["functions"])+report["unmapped"]==len(pcs)
        records.append(dict(corpus=corpus,action=action,tool=tool,exe_sha256=sha(exe),**record,**report))
        print(file.stem, len(pcs), report["unmapped"],
              [(r["symbol"],r["size"],r["count"]) for r in report["functions"][:3]],flush=True)
    assert len(records)==8
    with (DATA/"hotspots.json").open("x") as f:
        print(json.dumps(records,separators=(",",":")),file=f)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--analyze-only",action="store_true")
    if not parser.parse_args().analyze_only:
        profile()
    analyze()
