"""Compare changes of fixed surfaces across pairs of lights on the same simulated camera."""
import argparse
from itertools import combinations, groupby
from pathlib import Path

import numpy as np

from estimator import evaluate
from guard import gap
from method import norm3
from simulate import sources, table, DATA


def comparisons():
    # Match split and sensor. Never compare RGB ratios between two camera models.
    ordered = sorted(sources(), key=lambda row: row[:2])
    for (bank, model), group in groupby(ordered, key=lambda row: row[:2]):
        if bank == "additional":
            continue
        scenes = []
        for _, _, light, _, n, u, x, _, _, _ in group:
            # x has already been normalised by that scene's true native white.
            # Chromaticity removes a scalar exposure change as well.
            grey = np.tile(.25 * u, (600, 1))
            _, _, classes = evaluate(grey)
            scenes.append((light, norm3(n), norm3(x), int(classes[0])))
        for (a,n1,x1,c1), (b,n2,x2,c2) in combinations(scenes, 2):
            neutral = gap(n1,n2)
            if neutral > 5.:
                continue
            delta = 100 * np.expm1(np.max(np.abs(np.log(x1/x2)), axis=1))
            yield dict(bank=bank, model=model, lamp1=a, lamp2=b, greyChange=neutral,
                       class1=c1, class2=c2, peak=delta.max(), median=np.median(delta),
                       first=delta[0], fourth=delta[3])


def aggregate():
    pairs = list(comparisons())
    out = []
    for bank in ('primary','peers'):
        for window in (1., 2., 5.):
            for change in (True, False):
                group = [p for p in pairs if p['bank'] == bank and p['greyChange'] <= window
                         and (p['class1'] != p['class2']) == change]
                n = len(group)
                out.append(dict(bank=bank, greyMaxPct=window, referenceClassChanged=change, pairs=n,
                                anyAbove2=sum(p['peak']>2. for p in group),
                                medianAbove2=sum(p['median']>2. for p in group),
                                blueAbove2=sum(p['first']>2. for p in group) if bank=='primary' else '',
                                yellowAbove2=sum(p['fourth']>2. for p in group) if bank=='primary' else ''))
    return out


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', type=Path)
    args = cli.parse_args()
    table((args.write or DATA) / 'pairs.csv', aggregate(), args.write is not None)
