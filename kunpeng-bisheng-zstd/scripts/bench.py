"""Algorithm and CLI measurements. Write one verified JSON line per process."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile

from check import cli_options
from config import pairs, affinity
from corpus import sha
from monitor import run

ROOT = Path.cwd()


def verify_stream(decoder, frame, ref):
    # Verification is outside the measured process. Compare bytes, not compressed hashes.
    cmd = ["numactl","--physcpubind=4","--membind=0","nice","-n","10",
           decoder,"-qdc","--single-thread",frame]
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        sp.run(["cmp","-",ref],stdin=proc.stdout,check=True)
        if proc.wait():
            raise ValueError("decoder failed")


def trial(spec, base, log, temp, sizes, ref):
    enc = spec["action"] == "compress"
    which = spec["tool"]+str(spec["opt"])
    corpus = spec["corpus"]
    tar = ROOT/"corpus"/(corpus+".tar")
    stream = base/(corpus+".zst")
    n = spec["workers"]
    cores = affinity(n)
    exe = base/which
    raw = sizes[corpus]["bytes"]
    if spec["path"]=="mem":
        cmd=[exe/"mem",spec["action"],tar,stream,str(n)]
        usage=run(cmd,ROOT,log,cores)
        stats=json.loads(log.read_text().splitlines()[-1])
        assert stats["version"]==10507 and stats["iterations"]==1 and stats["verified"]
        assert stats["bytes"]==raw and 0<stats["ns"]<=usage["wall_ns"]
    else:
        src=tar if enc else stream
        # Same cached input and a new file in the same directory for each process.
        assert sha(src)==(sizes[corpus] if enc else ref["streams"][corpus])["sha256"]
        outfile=temp/("job.zst" if enc else "restored.tar")
        assert not outfile.exists()
        opts=cli_options(n) if enc else ["-d","--single-thread"]
        cmd=[exe/"zstd","-q",*opts,src,"-o",outfile]
        usage=run(cmd,ROOT,log,cores)
        stats=dict(ns=usage["wall_ns"],inner_cpu_ns=usage["cpu_ns"],bytes=raw,
                   compressed=outfile.stat().st_size if enc else stream.stat().st_size,
                   iterations=1,sha256=sha(outfile))
        if enc:
            peer=("bs" if spec["tool"]=="gcc" else "gcc")+which[-1]
            verify_stream(base/peer/"zstd",outfile,tar)
        else:
            sp.run(["cmp",tar,outfile],check=True)
            assert stats["sha256"]==sizes[corpus]["sha256"]
        # Only our own scratch output in the temporary directory.
        outfile.unlink()
        stats["verified"]=True
    if not enc:
        assert stats["compressed"]==ref["streams"][corpus]["bytes"]
        stats["stream_sha256"]=ref["streams"][corpus]["sha256"]
    assert usage["threads"]>0 and usage["polls"]>0
    return dict(**spec,**usage,**stats)


def main(stage, name):
    pilot = stage=="pilot"
    logdir=ROOT/"logs"/name
    logdir.mkdir()
    base=ROOT/"private"/stage
    sizes=json.loads((ROOT/"measurements/corpus.json").read_text())
    ref=json.loads((ROOT/f"measurements/check_{stage}.json").read_text())
    assert ref["passed"]
    markers=[json.loads(s) for s in (ROOT/f"measurements/clean_{stage}.jsonl").read_text().splitlines()]
    for m in markers:
        if "mem_sha256" in m:
            d=base/(m["tool"]+str(m["opt"]))
            assert sha(d/"zstd")==m["sha256"] and sha(d/"mem")==m["mem_sha256"]
    for c in sizes:
        assert sha(ROOT/"corpus"/(c+".tar"))==sizes[c]["sha256"]
        assert sha(base/(c+".zst"))==ref["streams"][c]["sha256"]
    with tempfile.TemporaryDirectory(dir=base) as scratch, (ROOT/f"measurements/{name}.jsonl").open("x") as f:
        index=0
        # Run every runtime cell before measuring. Driver additionally warms its own buffers.
        for warm in ([False] if pilot else [True,False]):
            for spec in pairs(pilot or warm):
                record = trial(spec,base,logdir/f"{index:04d}.log",Path(scratch),sizes,ref)
                record.update(warm=warm,index=index)
                print(json.dumps(record,separators=(",",":")),file=f,flush=True)
                index += 1
                if index%12==0:
                    print(name,index,"processes verified",spec["round"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["pilot","build"])
    parser.add_argument("name",choices=["try_runtime","runtime"])
    args=parser.parse_args()
    main(args.stage,args.name)
