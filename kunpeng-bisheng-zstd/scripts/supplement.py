"""Separate user-mode perf_event_open groups and an asynchronous I/O control study."""
import argparse
import json
from pathlib import Path
import subprocess as sp
import tempfile

from bench import verify_stream
from check import cli_options
from config import affinity
from corpus import sha
from extra_plan import extra_plan
from monitor import run

ROOT = Path.cwd()
BASE = ROOT/"private/build"


def one(spec, kind, dest, log, sizes, checks):
    corpus, workers = spec["corpus"], spec["workers"]
    tag = spec["tool"]+str(spec["opt"])
    raw = ROOT/f"corpus/{corpus}.tar"
    fixed = BASE/(corpus+".zst")
    ref = checks["streams"][corpus]
    size = sizes[corpus]
    enc = spec["action"]=="compress"
    if kind=="pmu":
        exe = ROOT/"private/pmu"/tag
        usage = run([exe,spec["action"],raw,fixed,"0"],ROOT,log,"4")
        events, result = [json.loads(s) for s in log.read_text().splitlines()[-2:]]
        assert events["enabled_ns"] >= events["running_ns"] > 0
        assert events["instructions"] > 0 and events["cycles"] > 0
        assert result["verified"] and result["bytes"]==size["bytes"] and result["iterations"]==1
        assert usage["threads"]==1 and result["version"]==10507
        if not enc:
            assert result["compressed"]==ref["bytes"]
        # Elapsed times from the wrapped binary are deliberately not used as runtime scores.
        return dict(**spec,**usage,**result,events=events,exe_sha256=sha(exe))
    source = raw if enc else fixed
    assert sha(source)==(size if enc else ref)["sha256"]
    target = dest/("out.zst" if enc else "out.tar")
    assert not target.exists()
    flags = cli_options(workers) if enc else ["-d","--single-thread"]
    opt = "--asyncio" if spec["async_io"] else "--no-asyncio"
    usage = run([BASE/tag/"zstd","-q",*flags,opt,source,"-o",target],ROOT,log,affinity(workers))
    assert usage["polls"] > 0 and usage["threads"] > 0
    if not spec["async_io"] and workers==0:
        assert usage["threads"]==1
    if enc:
        peer = ("gcc" if tag.startswith("bs") else "bs")+tag[-1]
        verify_stream(BASE/peer/"zstd",target,raw)
    else:
        sp.run(["cmp",target,raw],check=True)
        assert sha(target)==size["sha256"]
    record = dict(**spec,**usage,bytes=size["bytes"],compressed=target.stat().st_size if enc else ref["bytes"],
                  sha256=sha(target),input_sha256=sha(source),verified=True)
    target.unlink()  # only the private TemporaryDirectory output
    return record


def main(kind, pilot):
    data = ROOT/"measurements"
    name = kind + ("_pilot" if pilot else "")
    logdir = ROOT/"logs"/name
    checks = json.loads((data/"check_build.json").read_text())
    sizes = json.loads((data/"corpus.json").read_text())
    assert checks["passed"]
    for row in (data/"clean_build.jsonl").read_text().splitlines():
        m = json.loads(row)
        if "mem_sha256" in m:
            d = BASE/(m["tool"]+str(m["opt"]))
            assert sha(d/"zstd")==m["sha256"] and sha(d/"libzstd.a")==m["archive_sha256"]
    for c in sizes:
        assert sha(ROOT/"corpus"/(c+".tar"))==sizes[c]["sha256"]
        assert sha(BASE/(c+".zst"))==checks["streams"][c]["sha256"]
    if not pilot:
        pre = [json.loads(s) for s in (data/f"{kind}_pilot.jsonl").read_text().splitlines()]
        assert len(pre)==sum(r["warm"] for r in extra_plan(kind)) and all(m["verified"] for m in pre)
    logdir.mkdir()
    with tempfile.TemporaryDirectory(dir=BASE) as tmp, (data/f"{name}.jsonl").open("x") as f:
        for row in extra_plan(kind):
            if pilot and not row["warm"]:
                break
            record = one(row,kind,Path(tmp),logdir/f"{row['index']:04d}.log",sizes,checks)
            print(json.dumps(record,separators=(",",":")),file=f,flush=True)
            if (row["index"]+1) % (16 if kind=="pmu" else 40) == 0:
                print(name,row["round"],"verified",row["index"]+1,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("kind",choices=("io","pmu"))
    cli.add_argument("--pilot",action="store_true")
    args = cli.parse_args()
    main(args.kind,args.pilot)
