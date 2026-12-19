"""Rebuild the prior 600-block simulation and change the available colours.

Usage: python simulate.py [--write OUTPUT_FOLDER]
If no folder is supplied, compare results with the checked-in tables.
"""
import argparse
import csv
from pathlib import Path

import numpy as np

from colour_support import audit, prepare
from estimator import ROOT, M9, evaluate, target
from guard import gap
from method import mat, norm3
from native_cal import bind

DATA = ROOT / "evidence"
ANCHORS = {"A", "D65", "LED-B1", "LED-B5"}
EARLIER = {"A", "D65", "BB2500", "BB3100", "BB3750", "D50", "D75",
           "LED-B4", "LED-B2", "BB4250", "D55", "D60"}


def sources():
    with np.load(DATA / "primary.npz", allow_pickle=False) as p:
        for j, model in enumerate(p['models']):
            for i, source in enumerate(p['lights']):
                if source in ANCHORS:
                    continue
                xyz = p['xyz_kelvin'][i]
                reference = norm3(mat(M9, xyz[3]) @ xyz[:3])
                surfaces = p['surfaces'][j, i]
                ref = p['reference'][i]
                keep = np.arange(8) != 3  # remove yellow, patch 16
                yield ('primary', model, source, p['cm'], p['n'][j, i], reference,
                       surfaces, ref, surfaces[keep], ref[keep])
    with np.load(DATA / "peers.npz", allow_pickle=False) as p:
        test, alternate = [2, 4, 6, 8, 10], [1, 3, 5, 7, 9, 11]
        for j, model in enumerate(p['models']):
            for i, source in enumerate(p['lights']):
                if source in ('A', 'D65'):
                    continue
                split = 'additional' if source in EARLIER else 'peers'
                sensor = p['raw'][j, i]
                virtual = p['reference'][i]
                x, y = sensor / sensor[0], virtual / virtual[0]
                yield (split, model, source, p['cm'][j], sensor[0], norm3(virtual[0]),
                       x[test], y[test], x[alternate], y[alternate])


def balanced(x):
    grey = np.repeat(np.array([[.1], [.2], [.5]]), 3, axis=1)
    return np.vstack([np.tile(grey, (90, 1)), x[np.arange(330) % len(x)]])


def varying(rng, x, y, grey_share):
    grey = rng.random(600) < grey_share
    idx = rng.choice(len(x), size=600, p=rng.dirichlet(np.full(len(x), 2.)))
    a, b = x[idx].copy(), y[idx].copy()
    a[grey] = b[grey] = 1.
    level = np.exp2(rng.uniform(-4.7, -.65, (600, 1)))
    scatter = np.exp(rng.normal(0, .006, (600, 3)))
    return a * level * scatter, b * level


def layouts(x, y, alt_x, alt_y, prior, fresh):
    yield 'balanced', 'even', balanced(x), balanced(y)
    for name, share in zip(('mixed', 'sparse', 'dominant', 'empty'), (.35, .06, .8, 0.)):
        yield 'variable', name, *varying(prior, x, y, share)
    yield 'alternate', 'even', balanced(alt_x), balanced(alt_y)
    # Each new material is a convex mixture of two of the alternate surfaces.
    # All 600 locations use matching linear weights in the two cameras.
    for j in range(4):
        a, b = fresh.integers(0, len(alt_x), size=(2, 600))
        mix = fresh.random((600, 1))
        grey = fresh.random(600) < .45
        level = np.exp2(fresh.uniform(-2.5, -.5, (600, 1)))
        noise = np.exp(fresh.normal(0, .006, (600, 3)))
        def combine(patches):
            v = mix * patches[a] + (1. - mix) * patches[b]
            v[grey] = 1.
            return v * level
        yield 'blended', str(j), combine(alt_x) * noise, combine(alt_y)


def score(info, expected, n, u):
    base, choice = info['base'], info['mid_both']
    _, end, classes = expected
    true_white = target(*end)
    original = base['classes'] != classes
    changed = choice['classes'] != classes

    def metrics(path):
        reference = norm3(path['V'] @ n)
        return (gap(path['after'], true_white),
                gap(reference / path['after'], u / true_white))
    d0, g0 = metrics(base)
    d1, g1 = metrics(choice)
    return dict(errors=int(original.sum()), fixed=int((original & ~changed).sum()),
                lost=int((~original & changed).sum()), decision0=d0, decision1=d1,
                cast0=g0, cast1=g1, x=base['end'][0], y=base['end'][1],
                newX=choice['end'][0], newY=choice['end'][1], refX=end[0], refY=end[1])


def simulate(observe=None):
    prior, fresh = np.random.default_rng(1216), np.random.default_rng(19464)
    records = []
    for bank, model, lamp, cm, n, u, x, y, ax, ay in sources():
        assert np.array_equal(bind([17, 21], cm[::-1]), cm)
        prepared = prepare(cm, n)
        for layout, variant, a, b in layouts(x, y, ax, ay, prior, fresh):
            info, rule = audit(prepared, a * n)
            # Reference enters only here, after the rule made its decision.
            reference = evaluate(b * u)
            result = score(info, reference, n, u)
            if observe is not None:
                observe(bank, model, lamp, layout, variant, n, u, x, y,
                        info, rule, target(*reference[1]), a*n)
            records.append(dict(bank=bank, layout=layout, variant=variant, model=model,
                                lamp=lamp, **rule, **result))
    return records


def summary(records):
    out = []
    for bank in ('primary', 'peers', 'additional'):
        for layout in ('balanced', 'variable', 'alternate', 'blended'):
            tests = [r for r in records if (r['bank'], r['layout']) == (bank, layout)]
            for policy in ('always', 'stable', 'colour', 'diverse'):
                def allow(r):
                    if policy == 'always':
                        return True
                    if policy == 'diverse':
                        return r['colour'] and r['sectors'] >= 2
                    return r[policy]
                selected = [r for r in tests if allow(r)]
                wrong = sum(r['errors'] for r in tests)
                fixed = sum(r['fixed'] for r in selected)
                lost = sum(r['lost'] for r in selected)
                entry = dict(bank=bank, layout=layout, rule=policy, trials=len(tests),
                             used=len(selected), errors=wrong, fixed=fixed, lost=lost,
                             beforePct=wrong / (6 * len(tests)),
                             afterPct=(wrong + lost - fixed) / (6 * len(tests)))
                for metric in ('decision', 'cast'):
                    base = np.array([r[metric+'0'] for r in tests])
                    result = np.array([r[metric+str(int(allow(r)))] for r in tests])
                    entry.update({metric+'Before': base.mean(), metric+'After': result.mean(),
                                  metric+'Better': int((result < base - 1e-8).sum()),
                                  metric+'Worse': int((result > base + 1e-8).sum())})
                out.append(entry)
    return out


def validate(results, scores):
    prior = list(csv.DictReader((DATA / "prior_scores.csv").open()))
    for row in scores:
        if row['bank'] == 'additional' or row['layout'] not in ('balanced', 'variable'):
            continue
        if row['rule'] not in ('always', 'stable'):
            continue
        part, layout = ('nominal','balanced') if row['layout'] == 'balanced' else ('new','total')
        split = 'study' if row['bank'] == 'primary' else 'held'
        policy = 'all' if row['rule'] == 'always' else 'allowStable'
        saved = next(r for r in prior if (r['part'], r['layout'], r['split'], r['test'])
                     == (part, layout, split, policy))
        for name, other in [('trials','trials'), ('errors','mistakes'), ('fixed','corrected'),
                            ('lost','introduced'), ('used','used')]:
            assert row[name] == int(saved[other]), (name, row, saved)
        for name, other in [('decisionBefore','decisionBase'), ('decisionAfter','decisionTest'),
                            ('castBefore','castBase'), ('castAfter','castTest')]:
            assert abs(float(row[name])-float(saved[other])) < 1e-6, (name, row, saved)
    assert len(results) == 4160
    for r in results:
        assert not r['colour'] or r['stable']
    print("Reproduced eight archived comparisons including final white and cast.")


def table(path, rows, write):
    def cell(v):
        if isinstance(v, (float, np.floating)):
            return f'{v:.7f}'
        return str(v)
    norm = [{k:cell(v) for k, v in row.items()} for row in rows]
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(norm)
    else:
        with path.open(encoding="utf-8") as f:
            saved = list(csv.DictReader(f))
        if len(saved) != len(norm):
            raise ValueError(f'{path.name} row count changed')
        for i, (a,b) in enumerate(zip(norm,saved)):
            for k, v in a.items():
                if v != b[k] and ('.' not in v or abs(float(v)-float(b[k])) > 1e-6):
                    raise ValueError(f'{path.name} row {i+2} {k}: {v} vs {b[k]}')
    print(f'{len(rows):5d} rows', path.name)


def main():
    if not __debug__:
        raise SystemExit("This test uses assertions. Run without -O.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', type=Path, help="Write results to this directory instead of checking")
    args = cli.parse_args()
    results = simulate()
    scores = summary(results)
    validate(results, scores)
    for name, rows in [('support.csv', scores), ('flagged.csv', [r for r in results if r['stable']])]:
        table((args.write or DATA) / name, rows, args.write is not None)
    print(f"Checked {len(results)} synthetic scenes.")


if __name__ == '__main__':
    main()
