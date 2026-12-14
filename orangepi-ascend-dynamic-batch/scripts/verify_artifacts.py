"""Verify the portable publication and, when present, original board artifacts."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def manifest(path):
    files = set()
    for entry in path.read_text('utf-8').splitlines():
        digest, rel = entry.split('  ', 1)
        target = (ROOT / rel).resolve()
        assert ROOT in target.parents and rel not in files
        assert hashlib.sha256(target.read_bytes()).hexdigest() == digest, rel
        files.add(rel)
    return files


def load(rel):
    return json.loads((ROOT / rel).read_text('utf-8'))


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    files = manifest(ROOT / 'manifest-sha256.txt')
    assert {'blog.md', 'metadata.json', 'measurements/formal/requests.csv',
            'measurements/formal64/requests.csv', 'assets/split.png', 'assets/stages.png'} <= files
    evidence = ROOT / 'logs/remote-sha256.txt'
    if evidence.exists():
        print('Verified original board files:', len(manifest(evidence)))
    meta = load('metadata.json')
    article = (ROOT / 'blog.md').read_text('utf-8')
    assert article.startswith('# ' + meta['title'] + '\n')
    assert set(meta) == {'title', 'category', 'tags'} and meta['category'] == '昇腾'
    assert 3 <= len(meta['tags']) <= 6
    for fig in ('assets/split.png', 'assets/stages.png'):
        assert f']({fig})' in article and (ROOT / fig).read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
    for name in ['README.md', 'PUBLICATION.md', 'blog.md']:
        for dest in re.findall(r'\]\(([^)]+)\)', (ROOT / name).read_text('utf-8')):
            assert (ROOT / dest).exists(), dest
    for label in ['pilot', 'formal', 'pilot64', 'formal64']:
        script = 'compare64.py' if label.endswith('64') else 'analyze.py'
        subprocess.run([sys.executable, '-B', 'scripts/'+script, '--label', label, '--check'],
                       cwd=ROOT, stdout=subprocess.DEVNULL, check=True)
        print('PASS', label, load('measurements/'+label+'/summary.json')['requests'])
    main_data = load('measurements/formal/summary.json')
    extra = load('measurements/formal64/summary.json')
    assert main_data['requests'] + extra['requests'] == 47520
    assert main_data['executions'] + extra['requests'] == 52800
    def number(policy, n, q='p50'):
        rec = main_data['cases'][f'{policy}_{n}']['stats_us']['total']
        return format(rec[q], '.2f')
    appendix = (ROOT / 'README.md').read_text('utf-8')
    for n in (1, 16, 17, 32, 33, 64, 128):
        max_value = number('max128' if n <= 32 else 'static', n)
        assert f"| {n} | {max_value} | {number('dynamic',n)} | {number('static',n)} |" in appendix
    for n in (17, 33, 64):
        cells = [str(n)]
        for policy in ('dynamic', 'split'):
            plan = main_data['cases'][f'{policy}_{n}']['plan']
            cells.append(' + '.join(map(str, plan)))
            cells.append(number(policy,n)+' / '+number(policy,n,'p95'))
        row = '| ' + ' | '.join(cells) + ' |'
        assert row in article and row in appendix, row
    single, split = [main_data['cases'][p+'_33']['stats_us'] for p in ('dynamic','split')]
    saved = sum(single[x]['mean'] - split[x]['mean'] for x in ('pack', 'copy'))
    added = split['execute']['mean'] - single['execute']['mean']
    delta = split['total']['p50'] - single['total']['p50']
    assert f'{delta:.2f} 微秒' in article
    assert f'{saved:.2f} 微秒' in article and f'{added:.2f} 微秒' in article
    for label, stages in [('输入准备与拷贝', ('pack', 'copy')), ('同步执行', ('execute',)),
                          ('设置批量、读回、拼接等', ('set', 'read', 'other')), ('完整请求', ('total',))]:
        a, b = [sum(group[x]['mean'] for x in stages) for group in (single, split)]
        assert f'| {label} | {a:.2f} | {b:.2f} |' in article, label
    assert f"{split['total']['mean']-single['total']['mean']:.2f} 微秒" in article
    for n in (33, 64):
        a,b,c = [extra['cases'][f'{p}_{n}']['total']['p50']
                 for p in ('four_128','five_128','five_64')]
        assert f'| {n} | {a:.2f} | {b:.2f} | {c:.2f} | {(1-c/b)*100:.1f}% |' in article
    print('PASS', len(files), 'files, statistics, article tables, metadata and images')


if __name__ == '__main__':
    main()
