"""Rebuild the summary using Python's standard library. Never drop timing outliers."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import random
from statistics import mean, median

from plan import cases, FIELDS, GEARS, POOL, SEED, SIZES, SPLITS

ROOT = Path(__file__).resolve().parents[1]
STAGES = FIELDS[8:]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pct(items, q):
    vals = sorted(items)
    x = (len(vals)-1)*q
    k = int(x)
    return vals[k]+(x-k)*(vals[min(k+1, len(vals)-1)]-vals[k])


def micros(t):
    return round(t/1000, 4)


def summarize(folder):
    assert __debug__
    buildpath = folder.parent / 'build.json'
    build = json.loads(buildpath.read_text())
    run = json.loads((folder / 'run.json').read_text())
    assert run['build_sha256'] == digest(buildpath)
    assert run['requests_sha256'] == digest(folder / 'requests.csv')
    assert run['soc'] == build['soc'] and run['run_mode'] == 0
    assert run['pool'] == POOL and run['seed'] == SEED
    assert build['gears'] == list(GEARS) and build['onnx_checked_rows'] == sum(GEARS)
    for name, h in run['scripts'].items():
        assert digest(ROOT / 'scripts' / name) == h
    for name, m in build['models'].items():
        assert m['returncode'] == 0 and len(m['sha256']) == 64 and m['bytes'] > 0
        desc = run['descriptions'][name]
        batch = list(GEARS) if name == 'dynamic' else [int(name[6:])]
        assert desc['gears'] == batch
        assert desc['observed_dims'] == {str(b): [b, 128] for b in batch}
        assert desc['input_sizes'][desc['data_index']] == 1024 * max(batch)
        assert desc['output_capacity'] == 512 * max(batch)
    layouts = dict(cases())
    for n, policy in layouts:
        assert run['checked'][f'{policy}_{n}'] == run['checked'][f'dynamic_{n}']
    order = list(layouts)
    rng = random.Random(SEED)
    records = {key: [] for key in order}
    rounds = run['rounds']
    reps = run['repeats']
    count = 0
    with (folder / 'requests.csv').open(newline='') as f:
        stream = csv.DictReader(f)
        assert tuple(stream.fieldnames) == FIELDS
        for rd in range(rounds):
            for rep in range(reps):
                rng.shuffle(order)
                for k, key in enumerate(order):
                    row = next(stream)
                    assert (int(row['rows']), row['policy']) == key
                    assert [int(row[c]) for c in FIELDS[:4]] == [rd, rep, k, (rd*reps+rep)%POOL]
                    assert int(row['executions']) == len(layouts[key])
                    assert int(row['sent_rows']) == sum(layouts[key])
                    data = [int(row[c]) for c in STAGES]
                    assert min(data) >= 0 and data[-1] == sum(data[:-1]) and data[3] > 0
                    assert (data[2] == 0) == (key[1] in ('static', 'max128'))
                    records[key].append(data)
                    count += 1
        assert next(stream, None) is None
    assert run['verified_requests'] == count == len(layouts)*rounds*reps
    table = {}
    by_round = {}
    for (n, policy), rows in records.items():
        key = f'{policy}_{n}'
        by_round[key] = [mean(x[-1] for x in rows[i:i+reps]) for i in range(0, len(rows), reps)]
        metrics = {}
        for stage, values in zip(STAGES, zip(*rows)):
            metrics[stage[:-3]] = dict(p50=micros(median(values)), p95=micros(pct(values, .95)),
                                       mean=micros(mean(values)))
        table[key] = dict(plan=layouts[n, policy], stats_us=metrics,
                          round_mean_us=[micros(x) for x in by_round[key]])
    ratios = {}
    def compare(a, b):
        vals = [x/y for x, y in zip(by_round[a], by_round[b])]
        ratios[a + '/' + b] = dict(median=round(median(vals), 5),
                                    low=round(min(vals), 5), high=round(max(vals), 5),
                                    a_slower_rounds=sum(x > 1 for x in vals))
    for n in SIZES:
        compare(f'dynamic_{n}', f'static_{n}')
        if (n, 'max128') in layouts:
            compare(f'max128_{n}', f'dynamic_{n}')
        if n in SPLITS:
            compare(f'split_{n}', f'dynamic_{n}')
    for n in [16, 32]:
        compare(f'dynamic_{n+1}', f'dynamic_{n}')
    return dict(requests=count, executions=sum(map(len, layouts.values()))*rounds*reps,
                valid_rows=sum(n for n, p in layouts)*rounds*reps,
                repeats_per_case=reps*rounds, cases=table, ratios=ratios)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--label', default='formal')
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    if not __debug__ or not args.label.replace('-', '').replace('_', '').isalnum():
        raise ValueError('Enable assertions and choose an output label')
    folder = ROOT / 'measurements' / args.label
    result = summarize(folder)
    target = folder / 'summary.json'
    if args.check:
        assert json.loads(target.read_text()) == json.loads(json.dumps(result))
    else:
        with target.open('x') as f:
            f.write(json.dumps(result, indent=2) + '\n')
    print('PASS:', result['requests'], 'requests,', result['executions'], 'executions,',
          result['valid_rows'], 'valid rows')
    print('case                pack   copy    set   exec   read  other | p50_us p95_us')
    for key, values in result['cases'].items():
        d = values['stats_us']
        print(f'{key:16}', *[f"{v['p50']:6.2f}" for v in d.values()], f"{d['total']['p95']:6.2f}")
    for pair, stats in result['ratios'].items():
        print(pair, stats)
