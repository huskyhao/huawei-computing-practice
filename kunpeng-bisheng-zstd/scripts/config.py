"""Experimental design shared by execution and offline analysis."""
import random
SEED = 516703
BUILD_ROUNDS = 5
ROUNDS = 11
TOOLS = ("gcc","bs")
SETS = ("source","objects")
LEVELS = (2,3)
WORKERS = (0,1,4,8,16)
NAMES = [f"{t}{o}" for t in TOOLS for o in LEVELS]
JOB = 1 << 20


def builds(pilot=False):
    rng = random.Random(SEED)
    groups = [(t,o,j) for t in TOOLS for o in LEVELS for j in (1,8)]
    if pilot:
        groups = [g for g in groups if g[2]==8]
    for r in range(1 if pilot else BUILD_ROUNDS):
        rng.shuffle(groups)
        for slot,(tool,opt,jobs) in enumerate(groups):
            yield dict(round=r,slot=slot,tool=tool,opt=opt,jobs=jobs)


def pairs(pilot=False):
    rng = random.Random(SEED+1)
    cells = []
    for path in ("mem","file"):
        for corpus in SETS:
            for opt in LEVELS:
                for n in (WORKERS if opt==3 else (0,8)):
                    cells.append((path,corpus,opt,"compress",n))
                cells.append((path,corpus,opt,"decompress",0))
    for r in range(1 if pilot else ROUNDS):
        rng.shuffle(cells)
        for slot,(path,corpus,opt,action,n) in enumerate(cells):
            tools = list(TOOLS)
            if rng.randrange(2):
                tools.reverse()
            for pos,tool in enumerate(tools):
                yield dict(round=r,slot=slot,pos=pos,tool=tool,opt=opt,path=path,
                           corpus=corpus,action=action,workers=n)


def affinity(n):
    # The CLI may add read and write threads. Leave room for them and the main thread.
    return "4" if not n else f"4-{6+n}"
