"""Control for model compilation: force both 64 and 128 on the five-profile OM."""
import argparse
from contextlib import ExitStack
import csv
import json
import os
from pathlib import Path
import random
from statistics import mean, median
from types import SimpleNamespace

from analyze import digest, micros, pct
from plan import FIELDS, POOL, SEED, GEARS

ROOT = Path(__file__).resolve().parents[1]
CASES = [(n, p, g) for n in (33, 64) for p, g in [('four', 128), ('five', 128), ('five', 64)]]
PROFILES = sorted((*GEARS, 64))


def schedule(rounds, reps):
    order = CASES.copy()
    rng = random.Random(SEED)
    for rd in range(rounds):
        for rep in range(reps):
            rng.shuffle(order)
            for k, key in enumerate(order):
                yield rd, rep, k, (rd*reps+rep) % POOL, key


def extra_model(b, stack):
    acl = b.acl
    mid = b.value(acl.mdl.load_from_file, str(ROOT / 'models/plus64.om'))
    stack.callback(b.cleanup, acl.mdl.unload, mid)
    d = acl.mdl.create_desc()
    assert d
    stack.callback(b.cleanup, acl.mdl.destroy_desc, d)
    b.check(acl.mdl.get_desc(d, mid), 'get_desc')
    idx = b.value(acl.mdl.get_input_index_by_name, d, 'ascend_mbatch_shape_data')
    assert acl.mdl.get_num_inputs(d) == 2 and acl.mdl.get_num_outputs(d) == 1
    assert sorted(b.value(acl.mdl.get_dynamic_batch, d)['batch']) == PROFILES
    assert acl.mdl.get_input_data_type(d, 1-idx) == acl.mdl.get_output_data_type(d, 0) == 0
    sizes = [acl.mdl.get_input_size_by_index(d, i) for i in range(2)]
    capacity = acl.mdl.get_output_size_by_index(d, 0)
    assert sizes[1-idx] == 131072 and capacity == 65536
    inputs, srcs = b.dataset(stack, sizes)
    outputs, dsts = b.dataset(stack, [capacity])
    return SimpleNamespace(mid=mid, desc=d, ctrl=idx, inputs=inputs, outputs=outputs,
                           src=srcs[1-idx], dst=dsts[0], cap=sizes[1-idx])


def measure(args, out):
    import benchmark as b
    acl = b.acl
    out.mkdir(exist_ok=False)
    base = json.loads((out.parent / 'build.json').read_text())
    extra = json.loads((out.parent / 'plus64.json').read_text())
    assert extra['sha256'] == digest(ROOT / 'models/plus64.om')
    data, refs, _ = b.prepare(base)
    meta = dict(vars(args), affinity=sorted(os.sched_getaffinity(0)), seed=SEED,
                checked={}, profiles=PROFILES, verified_requests=0,
                script=digest(Path(__file__)), models=[base['models']['dynamic']['sha256'], extra['sha256']])
    with ExitStack() as stack:
        b.check(acl.init(), 'init')
        stack.callback(b.cleanup, acl.finalize)
        b.check(acl.rt.set_device(0), 'set_device')
        stack.callback(b.cleanup, acl.rt.reset_device, 0)
        ctx = b.value(acl.rt.create_context, 0)
        stack.callback(b.cleanup, acl.rt.destroy_context, ctx)
        assert b.value(acl.rt.get_run_mode) == 0 and acl.get_soc_name() == base['soc']
        models = {'four': b.Model('dynamic', stack), 'five': extra_model(b, stack)}
        plans = {k: [(models[k[1]], k[2], k[0])] for k in CASES}
        for key, parts in plans.items():
            n, policy, gear = key
            h = b.hashlib.sha256()
            for i in range(POOL):
                result, _ = b.request(parts, data[n][i])
                assert result == refs[n][i]
                assert b.value(acl.mdl.get_cur_output_dims, models[policy].desc, 0)['dims'] == [gear, 128]
                h.update(result)
            meta['checked'][f'{policy}_{gear}_{n}'] = h.hexdigest()
        print('All control outputs and shapes checked.', flush=True)
        for (n, p, g), parts in plans.items():
            for i in range(args.warmup):
                assert b.request(parts, data[n][i%POOL])[0] == refs[n][i%POOL]
        rows = []
        for rd, rep, k, i, key in schedule(args.rounds, args.repeats):
            n, p, g = key
            raw, metrics = b.request(plans[key], data[n][i])
            if raw != refs[n][i]:
                raise ValueError('Validation failed')
            rows.append([rd, rep, k, i, n, p, 1, g, *metrics])
        meta['verified_requests'] = len(rows)
    with (out / 'requests.csv').open('x', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(FIELDS)
        w.writerows(rows)
    meta['requests_sha256'] = digest(out / 'requests.csv')
    (out / 'run.json').write_text(json.dumps(meta, indent=2)+'\n')


def summarize(out):
    meta = json.loads((out / 'run.json').read_text())
    base = json.loads((out.parent / 'build.json').read_text())
    extra = json.loads((out.parent / 'plus64.json').read_text())
    ref = json.loads((out.parent / meta['reference'] / 'run.json').read_text())
    assert extra['returncode'] == 0 and extra['onnx_sha256'] == base['onnx_sha256']
    assert meta['models'] == [base['models']['dynamic']['sha256'], extra['sha256']]
    assert meta['script'] == digest(Path(__file__)) and meta['profiles'] == PROFILES
    assert meta['requests_sha256'] == digest(out / 'requests.csv')
    data = {k: [] for k in CASES}
    reps, rounds = meta['repeats'], meta['rounds']
    with (out / 'requests.csv').open(newline='') as f:
        reader = csv.reader(f)
        assert next(reader) == list(FIELDS)
        for rd, rep, pos, i, key in schedule(rounds, reps):
            row = next(reader)
            n, p, g = key
            assert row[:8] == list(map(str, [rd, rep, pos, i, n, p, 1, g]))
            times = list(map(int, row[8:]))
            assert len(times) == 7 and min(times) > 0 and sum(times[:-1]) == times[-1]
            data[key].append(times)
        assert next(reader, None) is None
    assert meta['verified_requests'] == len(data)*reps*rounds
    report = dict(requests=meta['verified_requests'], cases={}, ratios={})
    per_round = {}
    for (n, p, g), rows in data.items():
        name = f'{p}_{g}_{n}'
        assert meta['checked'][name] == ref['checked'][f'dynamic_{n}']
        report['cases'][name] = {field[:-3]: dict(p50=micros(median(v)), p95=micros(pct(v, .95)),
                                                   mean=micros(mean(v)))
                                 for field, v in zip(FIELDS[8:], zip(*rows))}
        per_round[name] = [mean(r[-1] for r in rows[k:k+reps]) for k in range(0,len(rows),reps)]
        print(name, report['cases'][name]['total'])
    for n in (33, 64):
        for p in ('four', 'five'):
            a, b = f'{p}_128_{n}', f'five_64_{n}'
            ratios = [x/y for x,y in zip(per_round[a], per_round[b])]
            report['ratios'][a+'/'+b] = dict(median=round(median(ratios),5),
                                             low=round(min(ratios),5), high=round(max(ratios),5),
                                             wins=sum(v > 1 for v in ratios))
    print('PASS:', report['requests'], report['ratios'])
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--label', required=True)
    p.add_argument('--reference', default='formal')
    p.add_argument('--rounds', type=int, default=11)
    p.add_argument('--repeats', type=int, default=160)
    p.add_argument('--warmup', type=int, default=32)
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    if not __debug__ or min(args.rounds, args.repeats, args.warmup) < 1:
        raise ValueError('Use assertions and positive counts')
    for label in (args.label, args.reference):
        if not label.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Choose simple labels')
    folder = ROOT / 'measurements' / args.label
    target = folder / 'summary.json'
    if args.check:
        assert json.loads(target.read_text()) == summarize(folder)
    else:
        measure(args, folder)
        with target.open('x') as f:
            f.write(json.dumps(summarize(folder), indent=2)+'\n')
