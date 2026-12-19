"""Separate the estimator inputs and return mapping. The public comparison uses synthetic cases.
The optional region analysis uses the owner's local archived study and M9 Standard tables.
"""
import argparse
from collections import defaultdict
from itertools import permutations, product
from pathlib import Path

import numpy as np

from colour_support import prepare, audit
from estimator import instrument, target, evaluate
from method import norm3, locus_history
from native_cal import bind
from private_replay import read
from simulate import sources, table, balanced, DATA


def changes(info, raw, bv):
    """Factor 1: acceptance and all singly accepted records.
    Factor 2: class of common records. Factor 3: x,y of common records.
    No class or position is extrapolated from a rejected block.
    """
    paths = [info['base'], info['mid_both']]
    classes = np.array([p['classes'] for p in paths])
    valid = classes >= 0
    common = valid.all(axis=0)
    q = np.array([np.floor(np.clip(raw @ p['V'].T * 16339 + .5, 0, 65535)).astype(int)
                  for p in paths])
    out = {}
    for gate, labels, pos in product((0, 1), repeat=3):
        codes = np.where(common[:,None], q[pos], q[gate])
        zones = np.where(common, classes[labels], classes[gate])
        assert np.array_equal((codes.min(1) > 100) & (codes.max(1) <= 13499), valid[gate])
        # The estimator traverses accepted blocks in original order. Override the class
        # only. All defaults, class means, area weights, blending and limits still run.
        engine = instrument()
        order = iter(zones[valid[gate]].tolist())
        engine.zone = lambda x, y: next(order)
        before, end = engine.run(codes.tolist(), int(bv))
        assert next(order, None) is None
        if gate == labels == pos:
            assert (before, end) == (paths[gate]['pre'], paths[gate]['end'])
        out[gate,labels,pos] = (before, end)
    return out


def public_examples():
    out = []
    for bank, model, lamp, cm, n, u, x, y, ax, ay in sources():
        if not ((bank == 'primary' and model == 'smooth' and lamp == 'D55') or
                (bank == 'peers' and model == 'Samsung Galaxy-S7-Edge' and lamp in ('LED-V2', 'Mix60'))):
            continue
        for name, a, b in [('balanced',x,y),('alternate',ax,ay)]:
            raw = balanced(a) * n
            info, _ = audit(prepare(cm,n), raw)
            reference = evaluate(balanced(b)*u)[1]
            for (gate, labels, pos), (before,end) in changes(info,raw,358).items():
                out.append(dict(model=model, lamp=lamp, palette=name, eligibility=gate,
                                classes=labels, coordinates=pos, preX=before[0], preY=before[1],
                                finalX=end[0], finalY=end[1], refX=reference[0], refY=reference[1]))
    return out


def attribution(values):
    """Average marginal change over all 24 orders of four interventions."""
    result = np.zeros(4)
    for order in permutations(range(4)):
        bits = [0]*4
        start = values[tuple(bits)]
        for i in order:
            bits[i] = 1
            stop = values[tuple(bits)]
            result[i] += (stop - start)/24
            start = stop
    net = values[1,1,1,1] - values[0,0,0,0]
    assert abs(result.sum() - net) < 1e-7
    return result


def private_analysis(root, firmware):
    # Use the trusted offline test bundle named in private-archives.sha256.
    import sys
    sys.path.insert(0, str(root.resolve()))
    import core, study
    data = root/'inputs'
    def npz(name):
        with np.load(data/name, allow_pickle=False) as f:
            return dict(f)
    core.setup(firmware, npz('colour.npz'))
    native = npz('native_pair.npz')
    m = bind(native['ids'],native['cm'],native['cc'],native['ab'])
    h = locus_history(m,np.load(data/'history.npy', allow_pickle=False))
    assert h is not None
    bv = {r['key']:int(r['Bv']) for r in read(data/'scene.csv')}
    grids, means = npz('blocks.npz'), npz('means.npz')
    meta, fit = npz('metadata.npz'), npz('fit.npz')
    archive = {(row['key'],row['area'],row['method']): row for row in read(root/'results/patches.csv')
               if row['method'] in ('base','mid_both') and row['policy']=='history' and row['stage']=='post' and row['colour']=='current'}
    groups = defaultdict(list)
    selected = []
    verified = 0
    for capture in read(data/'captures.csv'):
        key = capture['key']
        n = np.array([float(capture['nR']),1.,float(capture['nB'])])
        raw = grids[key]
        info, flags = audit(prepare(m,n,h),raw,bv[key],simulated=False)
        stages = changes(info,raw,bv[key])
        paths = ['base','mid_both']
        def inverse(path,end):
            return norm3(np.linalg.solve(info[paths[path]]['V'],target(*end)))
        base_white = inverse(0,stages[0,0,0][1])
        locked = core.matrix(base_white,meta,fit)[0]['current']
        for surface in ('skin','grey','light'):
            name = key+'_'+surface
            if name not in means:
                continue
            samples = means[name]
            if surface == 'light':
                samples = samples.reshape(1,-1,3)
            field = 'hue' if surface=='skin' else 'b'
            idx = 3 if surface=='skin' else 2
            values, fixed = {}, {}
            for state,(pre,end) in stages.items():
                for back in range(2):
                    white = inverse(back,end)
                    current = core.matrix(white,meta,fit)[0]['current']
                    measurement = study.score(samples/white,current,0,False,0)[idx]
                    frozen = study.score(samples/white,locked,0,False,0)[idx]
                    bits = state+(back,)
                    values[bits] = measurement
                    fixed[bits] = frozen
                    if len(set(bits))==1:
                        archived = float(archive[key,surface,paths[back]][field])
                        assert abs(measurement-archived)<1e-6
                        verified += 1
                    if flags['colour'] and state[0] == state[1] == state[2]:
                        selected.append(dict(region=surface, measurement=field, estimator=state[0],
                                             inverse=back, x=end[0], y=end[1],
                                             value=measurement, fixedLookup=frozen))
            assert all(max(s.values())-min(s.values()) < 90 for s in (values, fixed))  # no hue wrap
            first = values[0,0,0,0]
            def pack(v):
                return np.r_[v[0,0,0,0],v[1,1,1,0],v[0,0,0,1],v[1,1,1,1],attribution(v)]
            assert abs(first-fixed[0,0,0,0]) < 1e-7
            row = np.stack([pack(values), pack(fixed)])
            group = 'lampSkin' if surface=='skin' and capture['group']=='lamp' else surface
            groups[group].append(row)
            if surface=='skin':
                groups['allSkin'].append(row)
            if flags['colour']:
                groups['selected'+surface.capitalize()].append(row)
    assert verified == len(archive) == 38 and len(selected) == 8, (verified, len(selected), {k:len(v) for k,v in groups.items()})
    aggregate = []
    for name, entries in sorted(groups.items()):
        values, frozen = np.stack(entries,axis=1)
        headings = ['base','estimatorOnly','inverseOnly','both','eligibility','classes','coordinates','inverse']
        summary = dict(zip(headings, values.mean(axis=0)))
        totals = np.abs(values[:,4:])
        dominant = np.argmax(totals,axis=1)
        nonzero = totals.max(axis=1)>1e-8
        fixed_terms = np.abs(frozen[:,4:])
        aggregate.append(dict(group=name, n=len(entries), **summary,
                              fixedEnd=frozen[:,3].mean(), fixedInverse=frozen[:,7].mean(),
                              fixedInverseLargest=int(((fixed_terms.argmax(1)==3)&(fixed_terms.max(1)>1e-8)).sum()),
                              inverseLargest=int(np.sum((dominant==3)&nonzero)),
                              movedLower=int(np.sum(values[:,3]<values[:,0]-1e-8)),
                              movedHigher=int(np.sum(values[:,3]>values[:,0]+1e-8))))
    print(f"Verified {verified} archived endpoints. Only summary values are reported.")
    return aggregate, selected


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Use Python without -O.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', type=Path)
    cli.add_argument('--archive', type=Path, help='Optional trusted extracted native archive')
    cli.add_argument('--firmware', type=Path, help='Existing local M9 1.216 image for the optional run')
    args = cli.parse_args()
    if (args.archive is None) != (args.firmware is None):
        cli.error("Specify both --archive and --firmware for the local region test")
    def report(name, result):
        table((args.write or DATA)/name, result, args.write is not None)
    report('interventions.csv', public_examples())
    if args.archive:
        summary, selected = private_analysis(args.archive, args.firmware)
        report('region_summary.csv', summary)
        report('indoor_summary.csv', selected)
