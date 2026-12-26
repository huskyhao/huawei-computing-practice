"""Independent object-file crossover. No mixed binary enters the primary experiment."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import shutil
import subprocess as sp
import tempfile

from bench import verify_stream
from config import SEED,SETS,TOOLS
from corpus import sha
from monitor import run

ROOT=Path.cwd()
BASE=ROOT/"private"
DEST=BASE/"mix"
DATA=ROOT/"measurements"
UNITS={"compress":"zstd_double_fast.o","decompress":"zstd_decompress_block.o"}


def build():
    identity=json.loads((DATA/"identity.json").read_text())["builds"]
    api=list(map(json.loads,(DATA/"api_pilot.jsonl").read_text().splitlines()))
    assert len(api)==16 and all(r["verified"] for r in api)
    ar=Path(os.environ["BIN_DIR"])/"ar"
    def members(lib):
        names=sp.check_output([ar,"t",lib],text=True).splitlines()
        assert len(set(names))==len(names)==30 and set(UNITS.values())<=set(names)
        return {n:sha256(sp.check_output([ar,"p",lib,n])).hexdigest() for n in names}
    libs={t:BASE/"build"/(t+"3")/"libzstd.a" for t in TOOLS}
    assert all(sha(lib)==identity[t+"3"]["lib"] for t,lib in libs.items())
    originals={t:members(lib) for t,lib in libs.items()}
    assert list(originals["gcc"])==list(originals["bs"])
    DEST.mkdir()
    matrix={}
    with (ROOT/"logs/mix_build.log").open("x") as log:
        for base in TOOLS:
            for donor in TOOLS:
                for action,unit in UNITS.items():
                    key="_".join([base,donor,action])
                    work=DEST/key
                    work.mkdir()
                    lib=work/"libzstd.a"
                    shutil.copyfile(libs[base],lib)
                    if base!=donor:
                        sp.run([ar,"x",libs[donor],unit],cwd=work,check=True)
                        assert sha(work/unit)==originals[donor][unit]
                        sp.run([ar,"rcsD","libzstd.a",unit],cwd=work,check=True)
                    manifest=members(lib)
                    assert list(manifest)==list(originals[base])
                    changed=[k for k in manifest if manifest[k]!=originals[base][k]]
                    assert changed==([] if base==donor else [unit])
                    assert manifest[unit]==originals[donor][unit]
                    exe="api" if action=="compress" else "mem"
                    cmd=["make","-rR","-f",ROOT/"scripts/mix.mk","TOOL=gcc","OPT=3",
                         "OBJROOT="+str(BASE),"mix-"+exe]
                    sp.run(cmd,cwd=work,check=True,stdout=log,stderr=sp.STDOUT)
                    h=sha(work/exe)
                    if base==donor:
                        expected=identity[base+"3"]["mem"] if exe=="mem" else next(
                            r["exe_sha256"] for r in api if r["tool"]==base)
                        assert h==expected
                    matrix[key]=dict(lib_sha256=sha(lib),exe_sha256=h,exe=exe,unit=unit,members=manifest)
                    print(key,changed,"verified",flush=True)
    with (DATA/"mix_links.json").open("x") as f:
        print(json.dumps(dict(original=originals,linked=matrix),indent=2),file=f)


def design():
    rng=random.Random(SEED+9)
    blocks=[(c,api) for c in SETS for api in ("bulk","stream","decode")]
    variants=[(base,t) for base in TOOLS for t in TOOLS]
    i=0
    for r in range(-1,7):
        rng.shuffle(blocks)
        for slot,(c,api) in enumerate(blocks):
            rng.shuffle(variants)
            for pos,(base,donor) in enumerate(variants):
                action="decompress" if api=="decode" else "compress"
                yield dict(index=i,round=r,slot=slot,pos=pos,warm=r<0,corpus=c,base=base,tool=donor,
                           path=base+"_"+api,api=api,action=action,opt=3,workers=0)
                i+=1


def main(pilot):
    matrix=json.loads((DATA/"mix_links.json").read_text())["linked"]
    checks=json.loads((DATA/"check_build.json").read_text())
    inputs=json.loads((DATA/"corpus.json").read_text())
    api=list(map(json.loads,(DATA/"api_pilot.jsonl").read_text().splitlines()))
    assert checks["passed"]
    for c in SETS:
        assert sha(ROOT/"corpus"/(c+".tar"))==inputs[c]["sha256"]
        assert sha(BASE/"build"/(c+".zst"))==checks["streams"][c]["sha256"]
    if not pilot:
        pre=list(map(json.loads,(DATA/"mix_pilot.jsonl").read_text().splitlines()))
        assert len(pre)==24 and all(r["verified"] for r in pre)
    name="mix_pilot" if pilot else "mix"
    logs=ROOT/"logs"/name
    logs.mkdir()
    with (DATA/(name+".jsonl")).open("x") as out,tempfile.TemporaryDirectory(dir=BASE) as tmp:
        for s in design():
            if pilot and not s["warm"]:
                break
            c,mode=s["corpus"],s["api"]
            key="_".join((s["base"],s["tool"],s["action"]))
            info=matrix[key]
            exe=DEST/key/info["exe"]
            assert sha(exe)==info["exe_sha256"]
            src=ROOT/"corpus"/(c+".tar")
            frame=BASE/"build"/(c+".zst")
            dump=Path(tmp)/"out.zst"
            args=[exe,"decompress",src,frame,0] if mode=="decode" else [exe,src,mode,0]+([dump] if pilot else [])
            log=logs/f"{s['index']:03d}.log"
            usage=run(args,ROOT,log,"4")
            values=json.loads(log.read_text().splitlines()[-1])
            assert values["verified"] and values["bytes"]==inputs[c]["bytes"] and usage["threads"]==1
            if mode=="decode":
                assert values["compressed"]==checks["streams"][c]["bytes"]
                values["stream_sha256"]=checks["streams"][c]["sha256"]
            else:
                ref=[r for r in api if r["corpus"]==c and not r["workers"] and r["api"]==mode]
                assert len(ref)==2 and all(r["compressed"]==values["compressed"] for r in ref)
                if pilot:
                    assert all(r["sha256"]==sha(dump) for r in ref)
                    verify_stream(BASE/"build"/("gcc3" if s["tool"]=="bs" else "bs3")/"zstd",dump,src)
                    values["stream_sha256"]=sha(dump)
                    dump.unlink()
            print(json.dumps(dict(**s,**usage,**values,exe_sha256=info["exe_sha256"]),
                             separators=(",",":")),file=out,flush=True)
            if (s["index"]+1)%24==0:
                print(name,s["round"],"verified",s["index"]+1,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("step",choices=["link","pilot","measure"])
    args=parser.parse_args()
    if args.step=="link":
        build()
    else:
        main(args.step=="pilot")
