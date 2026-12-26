"""Randomized clean builds. Validate command lines, archive members and object provenance."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
from subprocess import check_output

from config import builds
from corpus import sha
from monitor import run

LAB = Path.cwd()
LOG = LAB/"logs"
SRC = Path(os.environ["SRC"])
MK = LAB/"scripts/zstd.mk"
CORES = "4-11"


def out(*args):
    return check_output(args,text=True,stderr=-2)


def make_cmd(spec, targets):
    return ["make","-rR","-f",MK,f"-j{spec['jobs']}","TOOL="+spec["tool"],
            "OPT="+str(spec["opt"]),*targets]


def product_info(directory, spec, logfile):
    cli = directory/"zstd"
    lib = directory/"libzstd.a"
    tool = spec["tool"]
    lines = logfile.read_text().splitlines()
    jobs = [line.split() for line in lines if " -c " in line and " -o " in line]
    lib_objs = sorted((directory/"lib").rglob("*.o"))
    objs = lib_objs+sorted((directory/"programs").glob("*.o"))
    assert len(jobs)==len(objs)==41 and len(lib_objs)==30
    assert sorted(out("ar","t",lib).splitlines())==sorted(o.name for o in lib_objs)
    expected = os.environ["GCC" if tool=="gcc" else "BISHENG"]
    for args in jobs:
        assert args[0]==expected
        assert [arg for arg in args if re.fullmatch("-O.*",arg)]==["-O"+str(spec["opt"])]
        assert {"-fno-lto","-DZSTD_MULTITHREAD","-DZSTD_DISABLE_ASM","-march=armv8.2-a",
                "-mtune=generic","-fPIE","-DXXH_NAMESPACE=ZSTD_","-DZSTD_LEGACY_SUPPORT=0"}<=set(args)
        assert not any(s.startswith(("-flto","-fprofile","-mcpu=")) for s in args)
    assert any(line.startswith(os.environ["BIN_DIR"]+"/ld ") and " libzstd.a " in line for line in lines)
    marker = "GCC:" if tool=="gcc" else "clang version"
    comments = [out("readelf","-p",".comment",o) for o in objs]
    assert all(marker.lower() in c.lower() for c in comments), comments[0]
    version = out(cli, "--version")
    assert "1.5.7" in version
    needed = re.findall(r"Shared library: \[(.+?)\]",out("readelf","-d",cli))
    assert "libc.so.6" in needed and not any("zstd" in s for s in needed)
    assert " ZSTD_compress2" in out("nm","--defined-only",cli)
    text_bytes = int(re.search(r"^\.text\s+(\d+)",out("size","-A",cli),re.M)[1])
    return dict(cli_bytes=cli.stat().st_size,text_bytes=text_bytes,archive_bytes=lib.stat().st_size,
                sha256=sha(cli),archive_sha256=sha(lib),objects=len(jobs),members=len(lib_objs),
                comment=comments[0].strip().splitlines()[-1].strip(),needed=needed)


def one(spec, label):
    tag = spec["tool"]+str(spec["opt"])
    key = f"clean_{label}_r{spec['round']}_{tag}_j{spec['jobs']}"
    base = LAB/"private"/key
    base.mkdir()
    for p in ["common","compress","decompress","dictBuilder"]:
        (base/"lib"/p).mkdir(parents=True)
    (base/"programs").mkdir()
    (base/"tests").mkdir()
    logfile = LOG/(key+".log")
    usage = run(make_cmd(spec,["zstd"]),base,logfile,CORES,sample=False)
    data = product_info(base,spec,logfile)
    # This link, the test programs and validation are explicitly outside the timer.
    if label=="pilot" or (spec["round"]==0 and spec["jobs"]==8 and label=="build"):
        run(make_cmd(spec,["fuzzer","zstreamtest","mem"]),base,LOG/(key+"_extra.log"),CORES,sample=False)
        dest = LAB/"private"/label/tag
        dest.mkdir(parents=True)
        for name in ("zstd","libzstd.a","mem","fuzzer","zstreamtest"):
            shutil.copy2(base/name,dest/name)
        data.update(mem_sha256=sha(dest/"mem"),driver_sha256=sha(LAB/"private/driver.o"))
    return dict(**spec,**usage,**data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage",choices=("pilot","build"))
    args = parser.parse_args()
    assert (LAB/"private/driver.o").exists()
    assert (LAB/"logs/identity.log").is_file()
    assert "BiSheng Enterprise 4.2.0.B009" in (LAB/"logs/identity.log").read_text()
    if args.stage=="build":
        assert json.loads((LAB/"measurements/check_pilot.json").read_text())["passed"]
    with (LAB/"measurements"/("clean_"+args.stage+".jsonl")).open("x") as dst:
        for spec in builds(args.stage=="pilot"):
            record = one(spec,args.stage)
            print(json.dumps(record,separators=(",",":")),file=dst,flush=True)
            print(spec,round(record["wall_ns"]/1e9,3),record["text_bytes"],flush=True)


if __name__=="__main__":
    main()
