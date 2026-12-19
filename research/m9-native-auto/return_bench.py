"""Score the same white decisions through alternative gain paths.
All correction code lives in transfer.py. Reference signals only enter scoring here.
"""
import argparse
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np

from colour_support import prepare, probe
from estimator import target, evaluate
from method import fraction
from simulate import DATA, sources, simulate, balanced, summary, validate, table
from transfer import balanced as basis, controls, instructions, output_matrix, expanded, MATCHES, rerun_swaps, SWAPS

PERTURB = np.array([[1.02,1,.98], [.98,1,1.02], [1.02,1,1.02], [.98,1,.98]])
PATHS = ('recorded','original','direct','originalVirtual','fullVirtual',
         'originalBasis','decisionPhone','decisionVirtual','gainRatio','cross')


def fit(x, y):
    """Six simulated material pairs at a reference lamp. Scoring control only."""
    green = x[:,1:2]
    x, y = x / green, y / green
    z = np.linalg.lstsq(x, y, rcond=None)[0].T
    w = np.linalg.solve(x.T @ x, np.ones(3))
    return z + np.outer(1-z.sum(axis=1), w/w.sum())


@lru_cache(maxsize=16)
def chart_matrices(bank, model):
    # A secondary evaluation, independent of the native interpolation.
    name = 'primary' if bank == 'primary' else 'peers'
    with np.load(DATA / (name+'.npz'), allow_pickle=False) as data:
        j = list(data['models']).index(model)
        out = []
        for light in ('A','D65'):
            i = list(data['lights']).index(light)
            if name == 'primary':
                x, y = data['surfaces'][j,i,:6], data['reference'][i,:6]
            else:
                actual, ref = data['raw'][j,i], data['reference'][i]
                train = [1,3,5,7,9,11]
                x, y = actual[train]/actual[0], ref[train]/ref[0]
            out.append(fit(x,y))
    assert np.max(abs(np.array(out).sum(axis=2)-1.)) < 1e-10
    return out


def lookups(bank, model, a, n):
    warm, cool = chart_matrices(bank,model)
    scale = fraction(a['K'])
    return {'native':basis(a['V'],n), 'chart':scale*warm+(1-scale)*cool}


def colour_gap(prediction, ideal):
    # RGB shares allow a zero channel after clipping. Keep an independent count of
    # scenes where a path produced a nonpositive channel before the clip.
    def shares(rgb):
        positive = np.maximum(rgb, 0.)
        total = positive.sum(axis=-1,keepdims=True)
        assert total.min() > 0
        return positive / total
    return 50 * np.abs(shares(prediction) - shares(ideal)).sum(axis=-1)


def all_paths(n, info, verify):
    a, b = info['base'], info['mid_both']
    params = (n, a['V'], b['V'], a['after'], b['after'])
    ops = controls(*params) if verify else instructions(*params)
    assert tuple(ops) == PATHS
    return ops


def score_row(matrices, raw, ideal):
    predicted = raw @ matrices.transpose(0,2,1)
    errors = colour_gap(predicted,ideal)
    return np.stack([errors[:,0], errors[:,1:].mean(axis=1),
                     (predicted<=0).any(axis=(1,2))],axis=1)


class Bench:
    def __init__(self, render=None):
        self.groups = defaultdict(list)
        self.sensor = defaultdict(list)
        self.render = render
        self.count = 0

    def observe(self, bank, model, lamp, layout, variant, n, u, x, y,
                info, flags, ref_end, grid, reported=None):
        reported = n if reported is None else reported
        ops = all_paths(reported, info, layout == 'balanced')
        rerun_swaps(ops,reported,info['base']['V'],info['mid_both']['V'],grid,358)
        # The test patches are held apart from those used in the chart scoring control.
        if bank == 'primary':
            x, y = x[-2:], y[-2:]
        raw = np.vstack([np.ones(3),x]) * n
        virtual = np.vstack([np.ones(3),y]) * (u/ref_end)
        for kind, matrix in lookups(bank,model,info['base'],reported).items():
            options = expanded(ops, lambda _: matrix)
            mats = np.stack([output_matrix(p,lut) for p,lut in options.values()])
            err = score_row(mats,raw,virtual)
            if self.render is not None:
                self.render(bank, model, lamp, layout, variant, kind, mats, raw, virtual, flags, ops, reported)
            self.groups[bank,layout,kind].append(err)
            if layout != 'biased':
                self.groups[bank,'all',kind].append(err)
                if flags['stable']:
                    self.groups[bank,'stable',kind].append(err)
                if flags['colour']:
                    self.groups[bank,'colour',kind].append(err)
                if info['base']['end'] == info['mid_both']['end']:
                    self.groups[bank,'unchanged',kind].append(err)
                else:
                    self.groups[bank,'moved',kind].append(err)
                if bank == 'peers':
                    self.sensor[model,kind].append(err)
        self.count += 1

    def bias(self):
        # Keep the actual RAW grid and virtual target fixed while biasing the supplied neutral.
        for bank,model,lamp,cm,n,u,x,y,_,_ in sources():
            raw, ref = balanced(x)*n, balanced(y)*u
            end = target(*evaluate(ref)[1])
            for j,scale in enumerate(PERTURB):
                reported = n*scale
                info, flags = probe(raw,358,prepare(cm,reported)[0])
                self.observe(bank,model,lamp,'biased',str(j),n,u,x,y,info,flags,end,raw,reported)


def metrics(items, names=('neutral','colour')):
    values = np.stack(items)
    original = values[:,PATHS.index('original')]
    for j,method in enumerate(PATHS + SWAPS + tuple(MATCHES)):
        row = dict(method=method, n=len(items))
        if values.shape[2] == 3:
            row['nonpositive'] = int(values[:,j,2].sum())
        for k,label in enumerate(names):
            gaps = values[:,j,k]
            delta = gaps-original[:,k]
            row[label+'Mean'] = gaps.mean()
            row[label+'P90'] = np.percentile(gaps,90)
            row[label+'Better'] = int((delta < -1e-7).sum())
            row[label+'Worse'] = int((delta > 1e-7).sum())
            row[label+'MaxLoss'] = max(0.,delta.max())
        yield row


def report(bench):
    aggregated, sensors = [], []
    for (bank,layout,kind), items in sorted(bench.groups.items()):
        for row in metrics(items):
            aggregated.append(dict(bank=bank,layout=layout,conversion=kind,**row))
    for (model,kind), items in sorted(bench.sensor.items()):
        for row in metrics(items):
            sensors.append(dict(model=model,conversion=kind,**row))
    return aggregated,sensors


def pipeline(bench):
    results = simulate(bench.observe)
    scores = summary(results)
    validate(results,scores)
    table(DATA/'support.csv',scores,False)
    table(DATA/'flagged.csv',[r for r in results if r['stable']],False)
    assert bench.count == 4160
    bench.bias()
    assert bench.count == 5824
    print('Verified 4,160 original scenes and 1,664 neutral perturbations.')


def smoke():
    seen = set()
    for bank,model,lamp,cm,n,u,x,y,_,_ in sources():
        if (bank,model) in seen:
            continue
        seen.add((bank,model))
        raw = balanced(x)*n
        info,flags = probe(raw,358,prepare(cm,n)[0])
        all_paths(n,info,True)
    assert len(seen) == 19
    print('Identity, endpoint and round-trip controls passed.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Keep assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quick',action='store_true')
    parser.add_argument('--write',type=Path)
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--firmware',type=Path)
    args = parser.parse_args()
    smoke()
    if not args.quick:
        render = None
        if args.firmware:
            if not args.archive:
                parser.error('The optional firmware scoring also needs --archive')
            from return_colour import ColourTest
            render = ColourTest(args.archive,args.firmware)
        bench = Bench(render)
        pipeline(bench)
        aggregate, by_sensor = report(bench)
        outputs = [('return_comparison.csv',aggregate),('return_sensors.csv',by_sensor)]
        if render:
            outputs.extend(render.tables(metrics))
        for name, rows in outputs:
            table((args.write or DATA)/name,rows,args.write is not None)
