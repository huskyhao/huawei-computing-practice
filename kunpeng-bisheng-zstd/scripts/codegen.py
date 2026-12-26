"""Relate the recorded PCs to the same executable's own objdump -d output."""
from collections import Counter
import argparse
import json
from pathlib import Path
import re

from config import TOOLS
from records import load, ROOT, DATA, valid

OPS=("ldr","ldp","str","stp")


def select(tool):
    rows=[r for r in load("hotspots") if r["tool"]==tool and r["action"]=="decompress"]
    assert len(rows)==2 and {r["corpus"] for r in rows}=={"source","objects"}
    assert all(r["exe_sha256"]==load("identity")["builds"][tool+"3"]["mem"] for r in rows)
    fn=rows[0]["functions"][0]
    assert fn["symbol"].startswith("ZSTD_decompressSequences")
    assert all(all(r["functions"][0][k]==fn[k] for k in ("symbol","size","static_mnemonics")) for r in rows)
    return rows,fn


def extract(tool,folder):
    rows,fn=select(tool)
    text=(folder/(tool+"3.dis")).read_text("utf8")
    label=re.search(r"^([0-9a-f]+) <"+re.escape(fn["symbol"])+r">:$",text,re.M)
    base=int(label[1],16)
    instructions={}
    for line in text[label.end():].splitlines():
        m=re.match(r"\s*([a-f0-9]+):\s+(\S+)\s*(.*)",line)
        if not m:
            continue
        offset=int(m[1],16)-base
        if offset>=fn["size"]:
            break
        instructions[offset]=(m[2],m[3].split("//")[0].strip())
    assert set(instructions)==set(range(0,fn["size"],4))
    assert Counter(v[0] for v in instructions.values())==fn["static_mnemonics"]
    stack={op:[i for i,(insn,args) in instructions.items() if insn==op
               and re.search(r"\[sp(?:,|\])",args)] for op in OPS}
    samples={}
    for row in rows:
        off,hits,op=row["functions"][0]["top"][0]
        mnemonic,operands=instructions[off]
        assert op==mnemonic and op in ("str","add")
        assert re.fullmatch(r"[a-z0-9,# \[\]]+",operands)
        samples[row["corpus"]]=dict(offset=off,hits=hits,op=op,operands=operands)
    return dict(symbol=fn["symbol"],size=fn["size"],exe_sha256=rows[0]["exe_sha256"],
                sp_offsets=stack,peak=samples)


def verify(data):
    assert set(data)==set(TOOLS)
    for t,record in data.items():
        rows,fn=select(t)
        assert valid(record["exe_sha256"]) and record["exe_sha256"]==rows[0]["exe_sha256"]
        assert (record["symbol"],record["size"])==(fn["symbol"],fn["size"])
        offsets=record["sp_offsets"]
        assert set(offsets)==set(OPS)
        for op,seq in offsets.items():
            assert seq==sorted(set(seq)) and len(seq)<=fn["static_mnemonics"][op]
            assert all(0<=i<fn["size"] and i%4==0 for i in seq)
        seen=[i for seq in offsets.values() for i in seq]
        assert len(seen)==len(set(seen))
        for row in rows:
            item=record["peak"][row["corpus"]]
            assert [item["offset"],item["hits"],item["op"]]==row["functions"][0]["top"][0]
            assert ("[sp" in item["operands"])==(item["offset"] in seen)
    return data


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--dis",type=Path,help="directory of logs/hotspots/*.dis from hotspots.py")
    parser.add_argument("--save",action="store_true",help="write new measurements/codegen.json")
    args=parser.parse_args()
    if not args.dis:
        assert not args.save
        verify(load("codegen"))
    else:
        out=verify({t:extract(t,args.dis) for t in TOOLS})
        if args.save:
            with (DATA/"codegen.json").open("x",encoding="utf8",newline="\n") as f:
                print(json.dumps(out,indent=2),file=f)
        else:
            assert out==load("codegen")
    print("PASS two symbol ranges, static mnemonics, stack offsets and hottest PCs")
