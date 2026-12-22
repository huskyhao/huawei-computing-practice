"""Find distribution changes hidden by the CTC path collapse."""
import argparse
import json

from analyze import load
from fetch import ROOT
from plan import WIDTHS

FOLDER = ROOT/"measurements/formal"


def compare(scores):
    valid = load(FOLDER/"validation.json")
    chars = valid["used"]
    tests = {(v["id"], v["backend"],v["width"]):v for v in valid["checks"]}
    ids = [s["id"] for s in load(ROOT/"corpus/index.json")["rows"]]
    diffs = {}
    for w in WIDTHS:
        pairs = [(tests[i,"cpu1",w],tests[i,"npu",w]) for i in ids]
        changes = []
        for cpu,npu in pairs:
            for step,(a,b) in enumerate(zip(cpu["path"],npu["path"],strict=True)):
                if a != b:
                    changes.append(dict(id=cpu["id"], step=step, cpu=chars[str(a)], npu=chars[str(b)]))
        peak = max((y for x,y in pairs), key=lambda y:y["max_diff"])
        item = dict(changed=changes, path_changes=sum(x["path"]!=y["path"] for x,y in pairs),
                    text_changes=sum(x["text"]!=y["text"] for x,y in pairs),
                    worst_id=peak["id"], max_diff=peak["max_diff"])
        if scores is not None:
            import numpy as np
            y,z = [scores[f'{b}_{w}_{peak["id"]}'][0] for b in ("cpu1","npu")]
            d = np.abs(y-z)
            t,c = map(int,np.unravel_index(d.argmax(),d.shape))
            assert float(d[t,c]) == peak["max_diff"]
            item["peak"] = dict(step=t, index=c, char=chars.get(str(c)), cpu=float(y[t,c]), npu=float(z[t,c]))
        diffs[str(w)] = item
    return diffs


def verify(full=False, write=False):
    if full or write:
        import numpy as np
        with np.load(FOLDER/"scores.npz", allow_pickle=False) as scores:
            info = compare(scores)
    else:
        info = compare(None)
    path = FOLDER/"contrast.json"
    if write:
        with path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(info, f, ensure_ascii=False, indent=2)
            f.write("\n")
    stored = load(path)
    for w,rec in stored.items():
        peak = rec["peak"]
        assert abs(abs(peak["cpu"]-peak["npu"])-rec["max_diff"]) < 1e-7
        assert peak["step"] < int(w)//8
        if not full and not write:
            rec.pop("peak")
    assert stored == info
    return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", action="store_true")
    ap.add_argument("--write", action="store_true")
    opts = ap.parse_args()
    if not __debug__:
        raise ValueError("Enable assertions")
    print(json.dumps(verify(opts.scores,opts.write), ensure_ascii=False, indent=2))
