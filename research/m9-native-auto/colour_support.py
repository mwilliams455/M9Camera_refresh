"""Check whether coloured cells support an existing change of the neutral class.
Only uses the actual scene, the reported neutral, calibration and the project estimator.
"""
from itertools import product

import numpy as np

from estimator import M9, evaluate, target
from guard import guards, gap
from native_cal import unit, variants

PATHS = ("base", "local_both", "mid_both")
OFFSETS = np.array([[1., 1., 1.]] + [
    [1. + .005 * r, 1., 1. + .005 * b]
    for r, b in product((-1, 0, 1), repeat=2) if r or b
])


def prepare(matrices, native, history=None):
    """Use the same nine source neutral estimates on every layout of a given scene."""
    whites = OFFSETS * unit(native)
    choices = variants(matrices, whites, M9, history)
    return [
        (n, {key: tuple(col[i] for col in choices[key]) for key in PATHS})
        for i, n in enumerate(whites)
    ]


def probe(raw, bv, prepared, simulated=True):
    n, paths = prepared
    common = 1. if simulated else (paths['base'][0] @ n)[1]
    info = {}
    for name, (matrix, kelvin, tint) in paths.items():
        transform = matrix * (common / (matrix @ n)[1])
        before, end, classes = evaluate(raw @ transform.T, bv)
        info[name] = dict(K=kelvin, D=tint, pre=before, end=end, classes=classes,
                          V=transform, after=target(*end), white=unit(transform @ n))
    return info, guards(n, raw, info)


def chromatic_votes(raw, n, info):
    """A disjoint set of blocks, using the same projections as the neutral vote."""
    good = (raw.min(1) > 0.) & (raw.max(1) < .9)
    safe = np.maximum(raw, 1e-10)
    distances = np.abs(np.log(safe / safe[:, 1:2] / n)).max(1)
    a, b, c = [info[key]['classes'] for key in PATHS]
    return good & (distances > np.log(1.10)) & (a >= 0) & (b >= 0) & (b == c) & (a != c)


def audit(prepared, raw, bv=358, simulated=True):
    """No scene ID, expected colour, sensor name, lamp name or target labels enter this rule."""
    if len(prepared) != 9:
        raise ValueError("Nine neutral probes required")
    central, flags = probe(raw, bv, prepared[0], simulated)
    results = dict(stable=False, colour=False, supported=0, sectors=0)
    if not flags['allow']:
        return central, results
    common = np.ones(600, dtype=bool)
    for j, pair in enumerate(prepared):
        info, test = (central, flags) if j == 0 else probe(raw, bv, pair, simulated)
        if not test['allow']:
            return central, results
        choice = info['mid_both']
        back = unit(np.linalg.solve(choice['V'], choice['after']))
        if j == 0:
            start = back
        if gap(start, back) > 1.:
            return central, results
        # Only count the same locations and the same class transition at all nine probes.
        common &= chromatic_votes(raw, pair[0], info)
        for name in ('base', 'mid_both'):
            common &= central[name]['classes'] == info[name]['classes']
    votes = int(common.sum())
    # Report angular diversity to reveal many repetitions of a single surface.
    normal = raw[common] / raw[common, 1:2] / prepared[0][0]
    red, blue = np.log(normal[:, [0, 2]]).T
    sector = np.floor(np.arctan2(blue, red) * 4 / np.pi + .5).astype(int) % 8
    sectors = int((np.bincount(sector, minlength=8) >= 3).sum())
    results.update(stable=True, supported=votes, colour=votes >= 10, sectors=sectors)
    return central, results
