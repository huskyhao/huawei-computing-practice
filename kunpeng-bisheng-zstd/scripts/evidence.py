"""Extract reproducible evidence from a completed build. Replace paths, keep flags and file hashes."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess as sp
from corpus import sha
from config import NAMES

ROOT = Path.cwd()
BIN = os.environ["BIN_DIR"]
LOG = ROOT/"logs"
DATA = ROOT/"measurements"

MAPPING = sorted([(os.environ[k],"$"+k) for k in (
        "BS_RESOURCE","BISHENG","GCC","LOADER","LIBGCC_DIR","GLIBC_INC","GLIBC_DIR",
        "GCC_RT","BIN_DIR","SRC","LAB")],key=lambda t:-len(t[0]))


def normalize(s):
    for path, tag in MAPPING:
        s=s.replace(path,tag)
    if re.search(r"/(?:home|tmp|nix/store|Users)/",s):
        raise ValueError("unrecognized root")
    return s


def get(*argv):
    return sp.check_output(argv,text=True).strip()


def main():
    lines=(LOG/"identity.log").read_text().splitlines()
    tags=("original_bisheng","private_bisheng","gcc","loader","ld","as","ar")
    paths=[os.environ[k] for k in ("BS_ORIGINAL","BISHENG","GCC","LOADER")]+[f"{BIN}/{t}" for t in tags[4:]]
    hashes={k:sha(Path(p)) for k,p in zip(tags,paths)}
    for k,p in zip(tags,paths):
        assert f"{hashes[k]}  {p}" in lines
    assert sum("probe.o" in s and f"{BIN}/as" in s for s in lines)==2
    assert sum(s=="Target: aarch64-unknown-linux-gnu" for s in lines)>=2
    versions=[s.strip() for s in lines if s.startswith((
        "BiSheng Enterprise","gcc version","ld.so (GNU libc)","GNU ld (GNU Binutils)",
        "GNU Make","Clang front end","GCC front end","Target:"))]
    records=[json.loads(s) for s in (DATA/"clean_build.jsonl").read_text().splitlines()]
    evidence=dict(sha256=hashes, versions=sorted(set(versions)),probes_gnu_as=2, builds={})
    for key in NAMES:
        entry,=[r for r in records if r["tool"]+str(r["opt"])==key and "mem_sha256" in r]
        tag=f"clean_build_r0_{key}_j8"
        cmds=(LOG/(tag+".log")).read_text().splitlines()
        extras=(LOG/(tag+"_extra.log")).read_text().splitlines()
        folder=ROOT/"private/build"/key
        for name,item in (("zstd","sha256"),("mem","mem_sha256"),("libzstd.a","archive_sha256")):
            assert sha(folder/name)==entry[item]
        compile_cmds=[shlex.split(s) for s in cmds if " -c " in s and " -o " in s]
        assert len(compile_cmds)==41
        # Re-run the actual compile driver with -### only to inspect the compiler/assembler subcommands.
        chosen,=[c for c in compile_cmds if c[-1]=="lib/compress/zstd_double_fast.o"]
        result=sp.run([*chosen,"-###"],cwd=ROOT/"private"/tag,stderr=sp.STDOUT,
                      stdout=sp.PIPE,text=True,check=True).stdout
        (LOG/f"expanded_{key}.txt").write_text(result)
        front,=[shlex.split(s) for s in result.splitlines() if " -cc1 " in s or
                ' "-cc1" ' in s or "/cc1 " in s or '/cc1" ' in s]
        assembly=[s for s in result.splitlines() if f"{BIN}/as" in s]
        opts=[s for s in front if re.fullmatch("-O.*",s)]
        assert opts==["-O"+key[-1]] and len(assembly)==1
        arch=[s for s in front if s.startswith(("-march=","-mtune=","+v8.","+neon"))]
        assert ("-march=armv8.2-a" in arch and "-mtune=generic" in arch) or (
            "+v8.2a" in arch and "generic" in front)
        assert len({tuple(c[:c.index("-c")]) for c in compile_cmds})==1
        link,=[s for s in cmds if s.startswith(f"{BIN}/ld ")]
        linkdriver,=[s for s in extras if s.startswith(f"{BIN}/ld ") and s.endswith(" -o mem")]
        assert " libzstd.a " in linkdriver and " libzstd.a " in link
        dependencies={}
        for exe in ("zstd","mem"):
            need=re.findall(r"Shared library: \[(.+?)\]",get("readelf","-d",folder/exe))
            assert "libc.so.6" in need and not any("zstd" in x for x in need)
            assert " ZSTD_compress2" in get("nm","--defined-only",folder/exe)
            dependencies[exe]=need
        evidence["builds"][key]=dict(command=normalize(" ".join(chosen)),ld=normalize(link),
            driver_ld=normalize(linkdriver),objects=sorted(c[-1] for c in compile_cmds),
            make=normalize(" ".join(json.loads(cmds[0]))),effective_opt=opts[0],
            target=arch,assembler="$BIN_DIR/as",needed=dependencies,
            cli=entry["sha256"],mem=entry["mem_sha256"],lib=entry["archive_sha256"])
        print(key,opts,arch,"GNU as",len(compile_cmds),"confirmed",flush=True)
    with (DATA/"identity.json").open("x") as f:
        print(json.dumps(evidence,indent=2),file=f)


if __name__=="__main__":
    main()
