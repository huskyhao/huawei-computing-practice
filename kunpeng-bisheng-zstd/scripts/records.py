"""Read and cross-check the experiment record. Standard library, no server required."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from config import (BUILD_ROUNDS, ROUNDS, SETS, TOOLS, NAMES, WORKERS, builds, pairs, affinity)
from extra_plan import extra_plan
from build_trace import trace_plan
from api_probe import design as api_plan
from window import plan as window_plan
from mix import design as mix_plan, UNITS
from schedule import design as schedule_plan, UNIT

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"measurements"


def load(name):
    return json.loads((DATA/(name+".json")).read_text("utf8"))


def lines(name):
    return [json.loads(s) for s in (DATA/(name+".jsonl")).read_text("utf8").splitlines()]


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def valid(x):
    return bool(re.fullmatch("[a-f0-9]{64}",x))


def corpora():
    info=load("corpus")
    assert set(info)==set(SETS)
    for key,c in info.items():
        rows=lines(key)
        assert sha(DATA/(key+".jsonl"))==c["manifest_sha256"]
        paths=[entry[0] for entry in rows]
        assert len(rows)==c["files"]==len(set(paths)) and paths==sorted(paths)
        assert sum(s for p,s,d in rows)==c["raw_bytes"] < c["bytes"]
        assert c["tar"]==key+".tar" and c["bytes"]%10240==0 and valid(c["sha256"])
        if key=="source":
            assert len(rows)==4808 and not any(p.endswith(".pyc") for p in paths)
        for p,n,d in rows:
            rel=PurePosixPath(p)
            assert not rel.is_absolute() and ".." not in rel.parts and valid(d) and n>=0
            if key=="objects":
                assert rel.suffix==".o"
        archive=ROOT/"corpus"/c["tar"]
        if archive.exists():
            assert sha(archive)==c["sha256"] and archive.stat().st_size==c["bytes"]
    return info


def portion(row,spec):
    assert all(row[k]==v for k,v in spec.items()), (row,spec)


def common(row,cores):
    assert row["rc"]==0 and row["cores"]==cores and 0<=row["load1"]<=48
    assert min(row["rss_kib"],row["wall_ns"],row["cpu_ns"])>0
    assert min(row[k] for k in ("major","minor","nvcsw","nivcsw","inblock","oublock"))>=0


def artifacts(stage):
    pilot=stage=="pilot"
    records=lines("clean_"+stage)
    selected={}
    for row,spec in zip(records,builds(pilot),strict=True):
        portion(row,spec)
        common(row,"4-11")
        assert row["threads"]==row["polls"]==0
        assert row["objects"]==41 and row["members"]==30
        assert set(row["needed"])=={"libpthread.so.0","libm.so.6","libc.so.6","ld-linux-aarch64.so.1"}
        marker="BiSheng Enterprise 4.2.0.B009 clang version 17.0.6" if row["tool"]=="bs" else "GCC: (GNU) 14.3.0"
        assert marker in row["comment"]
        assert 0<row["text_bytes"]<row["cli_bytes"] and row["archive_bytes"]>0
        assert valid(row["sha256"]) and valid(row["archive_sha256"])
        if row["round"]==0 and row["jobs"]==8:
            assert valid(row["mem_sha256"]) and valid(row["driver_sha256"])
            selected[row["tool"]+str(row["opt"])]=row
    assert set(selected)==set(NAMES) and len({r["driver_sha256"] for r in selected.values()})==1
    for r in records:
        chosen=selected[r["tool"]+str(r["opt"])]
        assert all(r[k]==chosen[k] for k in ("text_bytes","archive_bytes","cli_bytes","sha256","archive_sha256"))
    if not pilot:
        evidence=load("identity")
        assert all(valid(d) for d in evidence["sha256"].values()) and evidence["probes_gnu_as"]==2
        assert {"Target: aarch64-unknown-linux-gnu","Clang front end 17.0.6 (958fd14d28f0)",
                "GCC front end 14.3.0","GNU ld (GNU Binutils) 2.44","GNU Make 4.4.1"}<=set(evidence["versions"])
        groups=evidence["builds"]
        for name,r in selected.items():
            e=groups[name]
            assert (e["cli"],e["lib"],e["mem"])==(r["sha256"],r["archive_sha256"],r["mem_sha256"])
            assert len(set(e["objects"]))==41 and e["objects"]==groups["gcc2"]["objects"]
            assert e["effective_opt"]=="-O"+name[-1] and e["assembler"]=="$BIN_DIR/as"
            words=e["command"].split()
            assert words[0]==("$BISHENG" if name.startswith("bs") else "$GCC")
            assert [w for w in words if w.startswith("-O")]==[e["effective_opt"]]
            assert {"-march=armv8.2-a","-mtune=generic","-fno-lto","-DZSTD_DISABLE_ASM",
                    "-DZSTD_MULTITHREAD","-DZSTD_LEGACY_SUPPORT=0"}<=set(words)
            assert e["ld"]==groups["gcc2"]["ld"] and " libzstd.a " in e["ld"]
            assert e["driver_ld"]==groups["gcc2"]["driver_ld"] and "driver.o libzstd.a" in e["driver_ld"]
            assert e["needed"]["zstd"]==r["needed"] and not any("zstd" in s for s in e["needed"]["mem"])
    return records,selected


def checks(stage,sizes):
    result=load("check_"+stage)
    assert result["passed"] and len(result["tests"])==8 and len(result["cross"])==28
    assert {(t["build"],t["test"]) for t in result["tests"]}=={
        (b,t) for b in NAMES for t in ("fuzzer","zstreamtest")}
    assert all(t["rc"]==0 and t["args"][:2]==["-s317","-i32"] for t in result["tests"])
    cross={}
    for c in result["cross"]:
        name=c["build"]
        key=(c["corpus"],name,c["workers"])
        cross[key]=c
        assert c["decoder"]==("gcc" if name.startswith("bs") else "bs")+name[-1]
        assert c["rc"]==0 and c["restored"]==sizes[c["corpus"]]["sha256"] and valid(c["sha256"])
        assert 0<c["bytes"]<sizes[c["corpus"]]["bytes"]
    assert set(cross)=={(c,b,w) for c in SETS for b in NAMES for w in (WORKERS if b.endswith("3") else (0,8))}
    for c in SETS:
        ref=result["streams"][c]
        assert ref["producer"]=="gcc3" and valid(ref["sha256"])
        portion(cross[c,"gcc3",0],{k:ref[k] for k in ("bytes","sha256")})
    return result["streams"],cross


def outcome(row,source,stream,cross,kind):
    n=row["workers"]
    common(row,affinity(n))
    assert row["threads"]>=1 and row["polls"]>0 and row["verified"] is True
    assert row["bytes"]==source["bytes"] and 0<row["compressed"]<row["bytes"]
    compress=row["action"]=="compress"
    if not compress:
        assert n==0 and row["compressed"]==stream["bytes"]
    if kind=="io" or row.get("path")=="file":
        if compress:
            cell=cross[row["corpus"],row["tool"]+str(row["opt"]),n]
            assert row["compressed"]==cell["bytes"] and row["sha256"]==cell["sha256"]
        else:
            assert row["sha256"]==source["sha256"]
        if kind=="io":
            assert row["input_sha256"]==(source if compress else stream)["sha256"]
            if n==0 and not row["async_io"]:
                assert row["threads"]==1
        else:
            assert row["ns"]==row["wall_ns"] and row["cpu_ns"]==row["inner_cpu_ns"]
    else:
        assert row["version"]==10507 and row["iterations"]==1 and row["samples"]==0
        if n==0:
            assert row["threads"]==1
    if kind=="runtime":
        assert row["iterations"]==1 and 0<row["ns"]<=row["wall_ns"]
        assert 0<row["inner_cpu_ns"]<=row["cpu_ns"]+10000
        if not compress:
            assert row["stream_sha256"]==stream["sha256"]
    if kind=="pmu":
        pm=row["events"]
        assert valid(row["exe_sha256"]) and pm["enabled_ns"]>=pm["running_ns"]>0
        assert min(pm["cycles"],pm["instructions"])>0


def runtime(stage,sizes):
    streams,cross=checks(stage,sizes)
    pilot=stage=="pilot"
    rows=lines("try_runtime" if pilot else "runtime")
    order=[dict(**s,warm=w) for w in ([False] if pilot else [True,False]) for s in pairs(w or pilot)]
    for i,(r,s) in enumerate(zip(rows,order,strict=True)):
        portion(r,dict(**s,index=i))
        c=r["corpus"]
        outcome(r,sizes[c],streams[c],cross,"runtime")
    return [r for r in rows if not r["warm"]]


def supplement(kind,sizes):
    streams,cross=checks("build",sizes)
    for pilot in (True,False):
        rows=lines(kind+("_pilot" if pilot else ""))
        order=[s for s in extra_plan(kind) if not pilot or s["warm"]]
        for r,s in zip(rows,order,strict=True):
            portion(r,s)
            c=r["corpus"]
            outcome(r,sizes[c],streams[c],cross,kind)
    return [r for r in rows if not r["warm"]]


def profiles(selected,sizes):
    rows=load("hotspots")
    assert len(rows)==8
    result={}
    for r in rows:
        c=r["corpus"]
        assert r["exe_sha256"]==selected[r["tool"]+"3"]["mem_sha256"]
        assert r["verified"] and r["version"]==10507 and r["iterations"]>1
        assert r["bytes"]==sizes[c]["bytes"] and r["ns"]>=10**10 and r["samples"]>500
        assert sum(s["count"] for s in r["functions"])+r["unmapped"]==r["samples"]
        for f in r["functions"]:
            counts=dict(f["offsets"])
            assert f["count"]==sum(counts.values())
            assert all(0<=delta<f["size"] and n>0 for delta,n in counts.items())
            assert all(n==counts[d] and op in f["static_mnemonics"] for d,n,op in f["top"])
        result[c,r["action"],r["tool"]]=r
    assert set(result)=={(c,a,t) for c in SETS for a in ("compress","decompress") for t in TOOLS}
    return result


def traces():
    raw=lines("trace")
    validate_trace(raw,trace_plan())
    return raw


def validate_trace(raw,order):
    design=load("identity")["builds"]
    for row,spec in zip(raw,order,strict=True):
        portion(row,spec)
        common(row,"4-11")
        tag=spec["tool"]+str(spec["opt"])
        assert row["cli_sha256"]==design[tag]["cli"] and sorted(row["objects"])==design[tag]["objects"]
        events=[]
        for unit in row["objects"].values():
            assert 0<=unit["start"]<unit["end"]<=row["wall_ns"] and min(unit["cpu_us"],unit["rss_kib"])>0
            events.extend([(unit["start"],1),(unit["end"],-1)])
        n=0
        for _,delta in sorted(events):
            n+=delta
            assert 0<=n<=8
        assert n==0 and min(events)[0]==0


def schedules():
    design=load("identity")["builds"]
    for label,pilot in (("schedule_pilot",True),("schedule",False)):
        raw=lines(label)
        validate_trace(raw,[s for s in schedule_plan() if (s["round"]==-1)==pilot])
        for row in raw:
            assert row["goals"]==([UNIT,"zstd"] if row["first"] else ["zstd"])
            assert row["lib_sha256"]==design[row["tool"]+"3"]["lib"]
    return raw


def mixes():
    data=load("mix_links")
    original,links=data["original"],data["linked"]
    controls=load("identity")["builds"]
    api=[r for r in lines("api_pilot") if not r["workers"]]
    sizes=corpora()
    streams=load("check_build")["streams"]
    assert set(original)==set(TOOLS) and len(links)==8
    for t,m in original.items():
        expected={Path(k).name for k in controls[t+"3"]["objects"] if k.startswith("lib/")}
        assert set(m)==expected and len(m)==30 and all(valid(v) for v in m.values())
        for donor in TOOLS:
            for action,unit in UNITS.items():
                info=links["_".join((t,donor,action))]
                assert info["members"]==dict(m,**{unit:original[donor][unit]})
                assert list(info["members"])==list(m) and info["unit"]==unit
                assert valid(info["exe_sha256"]) and valid(info["lib_sha256"])
                assert info["exe"]==("api" if action=="compress" else "mem")
                if donor==t:
                    assert info["lib_sha256"]==controls[t+"3"]["lib"]
                    if action=="decompress":
                        assert info["exe_sha256"]==controls[t+"3"]["mem"]
                    else:
                        assert all(x["exe_sha256"]==info["exe_sha256"] for x in api if x["tool"]==t)
                else:
                    assert m[unit]!=original[donor][unit] and info["lib_sha256"]!=controls[t+"3"]["lib"]
    for label,pilot in (("mix_pilot",True),("mix",False)):
        rows=lines(label)
        for r,s in zip(rows,[x for x in mix_plan() if x["warm"] or not pilot],strict=True):
            portion(r,s)
            common(r,"4")
            key="_".join((r["base"],r["tool"],r["action"]))
            assert r["exe_sha256"]==links[key]["exe_sha256"]
            c=r["corpus"]
            assert 0<r["ns"]<=r["wall_ns"] and r["inner_cpu_ns"]>0 and r["threads"]==1
            assert r["verified"] and r["bytes"]==sizes[c]["bytes"]
            if r["api"]=="decode":
                assert r["iterations"]==1 and r["version"]==10507
                assert r["stream_sha256"]==streams[c]["sha256"] and r["compressed"]==streams[c]["bytes"]
            else:
                matches=[q for q in api if q["corpus"]==c and q["api"]==r["api"]]
                assert len(matches)==2 and all(q["compressed"]==r["compressed"] for q in matches)
                if pilot:
                    assert all(q["sha256"]==r["stream_sha256"] for q in matches)
    return [r for r in rows if not r["warm"]]


def api_records():
    sizes=corpora()
    _,cross=checks("build",sizes)
    baseline={}
    for name in ("api_pilot","api"):
        rows=lines(name)
        order=[p for p in api_plan() if name=="api" or p["warm"]]
        for r,s in zip(rows,order,strict=True):
            portion(r,s)
            common(r,affinity(r["workers"]))
            assert 0<r["ns"]<=r["wall_ns"] and r["inner_cpu_ns"]>0
            assert r["verified"] and r["bytes"]==sizes[r["corpus"]]["bytes"]
            assert r["polls"]>0 and r["threads"]>0
            assert valid(r["exe_sha256"]) and valid(r["driver_sha256"])
            key=(r["corpus"],r["tool"],r["workers"],r["api"])
            if name=="api_pilot":
                assert valid(r["sha256"])
                ref=cross[r["corpus"],r["tool"]+"3",r["workers"]]
                assert (r["sha256"]==ref["sha256"])==r["matches_cli"]
                if r["matches_cli"]:
                    assert r["compressed"]==ref["bytes"]
                baseline[key]=r
            else:
                assert all(r[k]==baseline[key][k] for k in (
                    "compressed","exe_sha256","driver_sha256","stream_in","stream_out"))
    assert len({r["driver_sha256"] for r in rows})==1
    return [r for r in rows if not r["warm"]]


def window_records():
    sizes=corpora()
    reference={(r["corpus"],r["tool"],r["api"]):r for r in lines("api_pilot") if not r["workers"]}
    variants={}
    result={}
    for kind in ("window","dispatch"):
        trials={}
        for label in (kind+"_pilot",kind):
            rows=lines(label)
            order=[s for s in window_plan(kind) if label==kind or s["warm"]]
            for row,s in zip(rows,order,strict=True):
                portion(row,s)
                common(row,"4")
                assert row["verified"] and row["threads"]==1 and row["step"]==131072
                assert 0<row["ns"]<=row["wall_ns"] and row["inner_cpu_ns"]>0
                c,t,path=row["corpus"],row["tool"],row["path"]
                assert sizes[c]["bytes"]==row["bytes"] and row["calls"]>=1
                for f in ("exe_sha256","object_sha256","sha256"):
                    assert valid(row[f])
                key=c,t,path
                frame=row["sha256"],row["compressed"],row["calls"]
                assert variants.setdefault(key,frame)==frame
                matches=sorted(api for api in ("bulk","stream")
                               if frame[0]==reference[c,t,api]["sha256"])
                assert matches==row["matches"]
                if path=="buffered":
                    assert "stream" in matches
                assert all(frame[1]==reference[c,t,api]["compressed"] for api in matches)
                mark=(row["exe_sha256"],row["object_sha256"],row.get("blocks"))
                assert trials.setdefault(key,mark)==mark
                if kind=="dispatch":
                    b=row["blocks"]
                    assert all(isinstance(n,int) and n>=0 for n in b.values())
                    assert b["plain_bytes"]+b["ext_bytes"]==row["bytes"]
                    # A stream call can feed more than one internal compression block.
                    assert 0<b["plain"]+b["ext"]<=row["bytes"]
                    for prefix in ("plain","ext"):
                        assert (b[prefix]==0)==(b[prefix+"_bytes"]==0)
                        assert b[prefix+"_bytes"]<=b[prefix]*row["step"]
                    events=row["events"]
                    assert events["enabled_ns"]>=events["running_ns"]>0
                    assert min(events["instructions"],events["cycles"])>0
            assert len({r["object_sha256"] for r in rows})==1
            for t in TOOLS:
                assert len({r["exe_sha256"] for r in rows if r["tool"]==t})==1
        result[kind]=[r for r in rows if not r["warm"]]
    return result


def read_all():
    if not __debug__:
        raise RuntimeError("Do not disable assertions")
    sizes=corpora()
    _,pre=artifacts("pilot")
    assert len(runtime("pilot",sizes))==72
    builds_data,selected=artifacts("build")
    assert all(pre[k]["driver_sha256"]==selected[k]["driver_sha256"] for k in selected)
    data=runtime("build",sizes)
    assert len(builds_data)==BUILD_ROUNDS*8 and len(data)==ROUNDS*72
    return builds_data,data,supplement("io",sizes),supplement("pmu",sizes),profiles(selected,sizes)
