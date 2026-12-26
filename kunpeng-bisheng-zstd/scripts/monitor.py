"""Linux wait4, pidfd and /proc accounting for one process."""
import json
import os
from pathlib import Path
import select
import subprocess as sp
import time


def run(cmd, cwd, log, cores, env=None, sample=True):
    # Only bind children. For a build, rusage.ru_maxrss is the largest child high-water mark.
    full = ["numactl", "--physcpubind="+cores, "--membind=0", "nice", "-n", "10", *map(str,cmd)]
    load = os.getloadavg()[0]
    if load > 48:
        raise RuntimeError(f"shared load too high: {load}")
    peak_threads = 0
    samples = 0
    with log.open("xb") as dest:
        dest.write((json.dumps(full)+"\n").encode())
        dest.flush()
        start = time.monotonic_ns()
        p = sp.Popen(full,cwd=cwd,stdout=dest,stderr=sp.STDOUT,env=env)
        fd = os.pidfd_open(p.pid)
        poll = select.poll()
        poll.register(fd,select.POLLIN)
        proc = Path(f"/proc/{p.pid}")
        try:
            while not poll.poll(4 if sample else -1):
                try:
                    peak_threads = max(peak_threads,len(os.listdir(proc/"task")))
                    samples += 1
                except FileNotFoundError:
                    pass
            stop = time.monotonic_ns()
            io = {}
        finally:
            os.close(fd)
            pid, status, usage = os.wait4(p.pid,0)
            p.returncode = os.waitstatus_to_exitcode(status)
        if p.returncode:
            raise RuntimeError(f"exit={p.returncode}: {log}\\n"+log.read_text(errors="replace")[-900:])
    return dict(wall_ns=stop-start, cpu_ns=round((usage.ru_utime+usage.ru_stime)*1e9),
                rss_kib=usage.ru_maxrss, nvcsw=usage.ru_nvcsw, nivcsw=usage.ru_nivcsw,
                major=usage.ru_majflt, minor=usage.ru_minflt, threads=peak_threads,
                polls=samples, cores=cores, load1=load, rc=p.returncode,
                inblock=usage.ru_inblock, oublock=usage.ru_oublock)
