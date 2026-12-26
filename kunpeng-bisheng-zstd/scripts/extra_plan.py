"""Separate, paired follow-up checks. Never pool these with the main runtime runs."""
import random
from config import SETS, SEED, TOOLS

EXTRA_ROUNDS = 7


def extra_plan(kind):
    rng = random.Random(SEED + {"pmu":2, "io":3}[kind])
    groups = [(c, o, a, 0) for c in SETS for o in (2, 3) for a in ("compress","decompress")]
    if kind == "io":
        groups += [(c, 3, "compress", 16) for c in SETS]
    index = 0
    for r in range(-1, EXTRA_ROUNDS):
        rng.shuffle(groups)
        for slot, (corpus, opt, action, workers) in enumerate(groups):
            variants = [(tool, aio) for tool in TOOLS for aio in ((True, False) if kind=="io" else (None,))]
            rng.shuffle(variants)
            for pos, (tool, aio) in enumerate(variants):
                yield dict(index=index, warm=r<0, round=r, slot=slot, pos=pos, corpus=corpus,
                           opt=opt, action=action, workers=workers, tool=tool, async_io=aio)
                index += 1
