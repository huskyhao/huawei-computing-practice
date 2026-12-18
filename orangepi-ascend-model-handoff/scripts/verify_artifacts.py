"""Verify public file hashes and reproduce the timing table from the CSV files."""
import argparse
import re
from analyze import LABELS, DATA, check, read_json, summarize
from plan import ROOT, digest, METHODS

MANIFEST = ROOT / "manifest-sha256.txt"
FILES = ["README.md", "blog.md", "PUBLICATION.md", "sources.md", "metadata.json",
         "assets/stages.png", "assets/rounds.png", "measurements/build.json"]
FILES += ["scripts/"+name for name in ("env.sh","run.sh","plan.py","build.py","benchmark.py",
                                        "analyze.py","verify_outputs.py","verify_artifacts.py","plot.py")]
FILES += [f"measurements/{label}/{item}" for label in LABELS
          for item in ("run.json","summary.json","requests.csv")]


def verify_article(groups):
    article = (ROOT/"blog.md").read_text(encoding="utf-8")
    meta = read_json(ROOT/"metadata.json")
    check(set(meta)=={"title","category","tags"} and meta["category"]=="昇腾", "metadata")
    check(3<=len(meta["tags"])<=6 and article.splitlines()[0]=="# "+meta["title"], "title/tags")
    check(re.findall(r"^## (.*)$", article, flags=re.M)==["一、实验目的","二、实验内容","三、实验结论"],
          "sections")
    check(re.findall(r"\]\((assets/[^)]+)\)", article)==["assets/stages.png","assets/rounds.png"],
          "figure paths")
    check(not re.search(r"https?://|20\d{2}[-年/]\d|今天|昨天", article), "article scope")
    a,b = groups["formal"],groups["control"]
    for m, label in zip(METHODS, ("Python 中转","直接拷贝","共享缓冲区","合并模型")):
        row = a["methods"][m]
        handoff = "—" if m=="merged" else f"{row['handoff']['p50_us']:.2f}"
        p50,p95 = row["total"]["p50_us"], row["total"]["p95_us"]
        outer = b["methods"][m]["total"]["p50_us"]
        expected = f"| {label} | {handoff} | {p50:.2f} | {p95:.2f} | {outer:.2f} |"
        check(expected in article, expected)
    for g in (a,b):
        check(all(x["rounds_lower"]==11 for x in g["comparisons"].values()), "round order")
        check(f"{g['comparisons']['d2d_to_shared']['p50_drop_pct']:.1f}%" in article, "D2D reduction")
    for key in ("python_bytes_to_shared", "shared_to_merged"):
        check(f"{a['comparisons'][key]['p50_drop_pct']:.1f}%" in article, key)
    for key in ("python_bytes_to_d2d", "d2d_to_shared", "shared_to_merged"):
        check(f"{a['comparisons'][key]['p50_drop_us']:.2f} μs" in article, key)
    check(f"{a['methods']['d2d']['total']['max_us']/1000:.2f} ms" in article, "maximum")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true", help="create missing manifest in a new package")
    args = p.parse_args()
    groups = {}
    for label in LABELS:
        group = summarize(label)
        check(group == read_json(DATA/label/"summary.json"), label)
        params = (group["rounds"], group["repeats"], group["warmup"], group["outer_only"])
        expected = (2,12,4,False) if label=="pilot" else (11,300,36,label=="control")
        check(params==expected, label)
        groups[label] = group
    verify_article(groups)
    expected = "".join(f"{digest(ROOT/f)}  {f}\n" for f in sorted(FILES)).encode("utf-8")
    if args.create:
        with MANIFEST.open("xb") as f:
            f.write(expected)
    check(MANIFEST.read_bytes()==expected, "SHA-256 manifest differs")
    print(f"PASS: {len(FILES)} files, 96 pilot + 26400 formal/control requests, timing table and comparisons")


if __name__ == "__main__":
    main()
