"""Optional independent implementation for each edit distance, plus one optimal breakdown."""

from collections import Counter
from argparse import ArgumentParser
from pathlib import Path
from rapidfuzz import __version__
from rapidfuzz.distance import Levenshtein
from common import normalize, ROOT, MODELS, read, store
from score import items


def audit(folder):
    rows = items(folder)
    report = {"rapidfuzz": __version__, "count": len(rows) * len(MODELS)}
    for m in MODELS:
        edits = Counter()
        for row in rows:
            ref = normalize(row["ref"])
            result = row["predictions"][m]
            out = normalize(result["text"])
            ops = Levenshtein.editops(ref, out)
            assert len(ops) == Levenshtein.distance(ref, out) == result["edits"]
            edits.update(op.tag for op in ops)
        report[m] = dict(edits)
        assert sum(edits.values()) == read(folder / "run.json")["edits"][m]
    return report


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("folder", type=Path, nargs="?", default=ROOT / "measurements/quality")
    cli.add_argument("--write", action="store_true")
    opt = cli.parse_args()
    data = audit(opt.folder)
    if opt.write:
        store(opt.folder / "edit_check.json", data)
    else:
        assert data == read(opt.folder / "edit_check.json")
    print(data)
