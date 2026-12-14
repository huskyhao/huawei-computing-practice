"""Verify the portable snapshot, including saved summaries and article metadata."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def check(ok, label):
    if not ok:
        raise ValueError(label)


def main():
    lines = (ROOT / "manifest-sha256.txt").read_text("utf-8").splitlines()
    entries = set()
    for line in lines:
        digest, path = line.split("  ", 1)
        p = (ROOT / path).resolve()
        check(ROOT in p.parents and path not in entries, path)
        check(sha256(p.read_bytes()).hexdigest() == digest, path)
        entries.add(path)
    check({"blog.md", "metadata.json", "assets/crc32.png", "src/crc.c",
           "measurements/formal/raw.csv", "measurements/fixed64/raw.csv"} <= entries,
          "missing manifest entries")
    article = (ROOT / "blog.md").read_text("utf-8")
    meta = json.loads((ROOT / "metadata.json").read_text("utf-8"))
    check(set(meta) == {"title", "category", "tags"} and
          article.startswith("# " + meta["title"] + "\n") and
          meta["category"] == "鲲鹏" and 3 <= len(meta["tags"]) <= 6, "metadata")
    check("](assets/crc32.png)" in article and
          (ROOT / "assets/crc32.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), "figure")
    subprocess.run([sys.executable, "scripts/analyze.py", "--check"], cwd=ROOT, check=True)
    for group, label in [('formal', '通用函数'), ('fixed64', '增加 64 B 专用分支')]:
        stats = json.loads((ROOT / 'measurements' / group / 'summary.json').read_text('utf-8'))
        rates = stats['lengths']['64']['throughput']
        serial, interleaved = [rates[method]['wall']['median'] for method in ('serial4','interleave4')]
        paired = stats['lengths']['64']['paired']['interleave4/serial4']['wall']
        row = (f'| {label} | {serial:.3f} | {interleaved:.3f} | '
               f"{paired['median']:.3f} | {paired['wins']} / 11 |")
        check(row in article, row)
        if group == 'formal':
            for n, name in [('64','64 B'), ('1500','1500 B'), ('4096','4 KiB'), ('65536','64 KiB')]:
                entry = stats['lengths'][n]
                methods = ('byte_table','hw_byte','hw_word','serial4','interleave4')
                vals = [f"{entry['throughput'][m]['wall']['median']:.3f}" for m in methods]
                check('| ' + ' | '.join([name, *vals]) + ' |' in article, name)
                check(f"{entry['paired']['interleave4/serial4']['wall']['median']:.3f}" in article, n)
            check(f"{rates['hw_word']['wall']['median']:.3f} GB/s" in article, 'plain loop')
            paired = stats['lengths']['64']['paired']['interleave4/hw_word']['wall']['median']
            check(f'{paired:.3f} 倍' in article, 'paired ratio')
    print(f"PASS {len(entries)} files, metadata, figure, analysis")


if __name__ == "__main__":
    main()
