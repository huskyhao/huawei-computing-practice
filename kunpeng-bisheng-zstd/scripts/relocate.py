"""Optional second pilot in another directory. Keep all original programs intact."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

import records as r


def verify(data, identity, corpus):
    assert data["corpus"] == corpus
    assert data["trials"] == 72 and data["upstream"] is True
    assert set(data["programs"]) == set(r.NAMES)
    for name, item in data["programs"].items():
        base = identity["builds"][name]
        for key in ("lib", "mem", "cli"):
            assert r.valid(item[key]) and item[key] == base[key]
        assert r.valid(item["raw_cli"]) and item["raw_cli"] != item["cli"]
        assert item["embedded"] and item["mapped"] == item["embedded"]
        assert all(p.startswith("programs/") and p.endswith(".c") and ".." not in p
                   for p in item["embedded"])
    return data


def inspect_sources(binary, prefix):
    raw = binary.read_bytes()
    return sorted(p.relative_to(prefix).as_posix() for p in (prefix/"programs").glob("*.c")
                  if os.fsencode(str(p)) in raw)


def run(original, reference):
    root = r.ROOT
    src = Path(os.environ["SRC"])
    assert src.resolve() != original and original.is_dir() and src.is_dir()
    assert root == Path.cwd() and root == Path(os.environ["LAB"])
    data = dict(corpus=r.corpora(), upstream=r.load("check_pilot")["passed"], programs={})
    data["trials"] = len(r.runtime("pilot", data["corpus"]))
    stage = root/"private"/"mapped"
    stage.mkdir()
    extra = stage/"path.mk"
    extra.write_text("CC_CMD += -fmacro-prefix-map=$(SRC)=$(ORIGINAL)\n", encoding="utf8")
    for name in r.NAMES:
        incoming = root/"private"/"pilot"/name
        out = stage/name
        (out/"programs").mkdir(parents=True)
        shutil.copyfile(incoming/"libzstd.a", out/"libzstd.a")
        cmd = ["numactl", "--physcpubind=4-11", "--membind=0", "nice", "-n", "10",
               "make", "-rR", "-f", root/"scripts"/"zstd.mk", "-f", extra, "-j8",
               "-o", "libzstd.a", "TOOL="+name[:-1], "OPT="+name[-1],
               "ORIGINAL="+str(original), "zstd"]
        with (root/"logs"/("mapped-"+name+".log")).open("x") as log:
            subprocess.run(cmd, cwd=out, stdout=log, stderr=subprocess.STDOUT, check=True)
        assert len(list((out/"programs").glob("*.o"))) == 11
        assert r.sha(incoming/"libzstd.a") == r.sha(out/"libzstd.a")
        data["programs"][name] = dict(raw_cli=r.sha(incoming/"zstd"), cli=r.sha(out/"zstd"),
                                      mem=r.sha(incoming/"mem"), lib=r.sha(out/"libzstd.a"),
                                      embedded=inspect_sources(incoming/"zstd", src),
                                      mapped=inspect_sources(out/"zstd", original))
        print(name, data["programs"][name], flush=True)
    def read(key):
        return json.loads((reference/(key+".json")).read_text("utf8"))
    verify(data, read("identity"), read("corpus"))
    with (r.DATA/"relocation.json").open("x", encoding="utf8", newline="\n") as f:
        print(json.dumps(data, indent=2), file=f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--original-src", type=Path)
    parser.add_argument("--reference", type=Path, help="first run's measurements directory")
    args = parser.parse_args()
    if args.original_src and args.reference:
        run(args.original_src.resolve(), args.reference.resolve())
    elif args.original_src or args.reference:
        parser.error("provide both paths or neither")
    else:
        verify(r.load("relocation"), r.load("identity"), r.corpora())
    print("PASS both corpora, four libraries, drivers and path-mapped CLI programs")
