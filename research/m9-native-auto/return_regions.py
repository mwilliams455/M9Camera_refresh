"""Re-render saved linear measurements locally. Only aggregate data leave this routine."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np

from colour_support import audit, prepare
from method import locus_history
from native_cal import bind
from private_replay import read
from simulate import DATA, table
from transfer import controls, expanded, rerun_swaps


def regions(root, firmware):
    sys.path.insert(0, str(root.resolve()))
    import core, study
    data = root / 'inputs'

    def fetch(name):
        with np.load(data / name, allow_pickle=False) as f:
            return dict(f)

    core.setup(firmware, fetch('colour.npz'))
    native = fetch('native_pair.npz')
    m = bind(native['ids'], native['cm'], native['cc'], native['ab'])
    h = locus_history(m, np.load(data/'history.npy', allow_pickle=False))
    assert h is not None
    bv = {r['key']: int(r['Bv']) for r in read(data/'scene.csv')}
    grids, means = fetch('blocks.npz'), fetch('means.npz')
    meta, fit = fetch('metadata.npz'), fetch('fit.npz')
    archive = {(row['policy'],row['key'],row['area'],row['method']): row
               for row in read(root/'results/patches.csv')
               if row['method'] in ('base','mid_both') and row['stage']=='post'
               and row['colour']=='current'}
    samples = defaultdict(list)
    verified = 0
    flags_count = []
    for policy, history in [('history', h), ('asShot', None)]:
        flags_count.append(0)
        for capture in read(data/'captures.csv'):
            key = capture['key']
            n = np.array([float(capture['nR']), 1., float(capture['nB'])])
            info, flags = audit(prepare(m,n,history), grids[key], bv[key], simulated=False)
            flags_count[-1] += int(flags['colour'])
            a, b = info['base'], info['mid_both']
            ops = controls(n, a['V'], b['V'], a['after'], b['after'])
            rerun_swaps(ops,n,a['V'],b['V'],grids[key],bv[key])
            frozen = core.matrix(n, meta, fit)[0]['current']
            for surface in ('skin','grey','light'):
                name = key+'_'+surface
                if name not in means:
                    continue
                raw = means[name]
                if surface == 'light':
                    raw = raw.reshape(1,-1,3)
                labels = [surface]
                if surface == 'skin':
                    labels.append('lampSkin' if capture['group'] == 'lamp' else 'otherSkin')
                if flags['colour']:
                    labels.append('selected'+surface.capitalize())
                for lookup in ('frozen','usual'):
                    def get_matrix(white):
                        return frozen if lookup == 'frozen' else core.matrix(white,meta,fit)[0]['current']
                    for path, ((white, gain),matrix) in expanded(ops,get_matrix).items():
                        render = gain[:,None] * matrix
                        values = study.score(raw / white, render, 0, False, 0)
                        if lookup == 'usual' and path in ('original','direct'):
                            saved = archive[policy,key,surface,{'original':'base','direct':'mid_both'}[path]]
                            for v, field in zip(values, ('L','a','b','hue')):
                                if saved[field]:
                                    assert abs(v - float(saved[field])) < 1e-6
                            verified += 1
                        for label in labels:
                            samples[policy,lookup,label,path].append(values)
    assert verified == len(archive) == 76 and flags_count == [1,0]
    print(f'Verified {verified} region endpoints over both policies. Selected counts {flags_count}.')
    result = []
    for (policy,lookup,label,path), data in sorted(samples.items()):
        sample = np.array(data)
        idx = 3 if 'skin' in label.lower() else 2
        baseline = np.array(samples[policy,lookup,label,'original'])
        change = sample[:,idx] - baseline[:,idx]
        if idx == 3:
            assert abs(change).max() < 90
        mean = sample.mean(axis=0)
        result.append(dict(white=policy, lookup=lookup, group=label, method=path, n=len(sample),
                           L=mean[0], a=mean[1], b=mean[2], hue=mean[3] if idx==3 else '',
                           shiftMean=change.mean(), shiftMedian=np.median(change),
                           shiftAbsMean=abs(change).mean(), shiftAbsMax=abs(change).max(),
                           lower=int((change < -1e-8).sum()), higher=int((change > 1e-8).sum())))
    return result


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--archive', type=Path, required=True)
    cli.add_argument('--firmware', type=Path, required=True)
    cli.add_argument('--write', type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'transfer_regions.csv', regions(args.archive,args.firmware),
          args.write is not None)
    from anchors import anchor_test
    table((args.write or DATA)/'anchor_test.csv', anchor_test(args.archive,args.firmware),
          args.write is not None)
