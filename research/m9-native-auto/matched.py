"""Same neutral, different light. Separate known surfaces from unknown material mixtures.

This is an existence experiment on model-derived linear signals. No claim about prevalence.
"""
import argparse
from pathlib import Path

import numpy as np

from colour_support import prepare, audit
from estimator import evaluate, M9
from method import mat, norm3, td0
from simulate import DATA, balanced, table

LAMPS = ('D55', 'D75', 'FL9', 'A')
PATCHES = (13, 14, 15, 16, 17, 18, 1, 2)


def neutral_reference(xyz):
    temp, _ = td0(xyz)
    u = norm3(mat(M9, temp) @ xyz)
    # Include a grey ramp covering all three levels of the 270 neutral test blocks.
    grey = np.tile(np.array([.1, .2, .5]), 200)[:, None]
    classes = evaluate(grey * u)[2]
    assert len(set(classes)) == 1
    _, end, _ = evaluate(np.tile(.25 * u, (600, 1)))
    return int(classes[0]), end


def signals():
    results, chart = [], []
    with np.load(DATA / "primary.npz", allow_pickle=False) as p:
        labels = list(p['lights'])
        basis = [labels.index(s) for s in LAMPS]
        led = labels.index('LED-V2')
        xyz = p['xyz_kelvin'][:, :3]
        for j, model in enumerate(p['models']):
            # Unit-Y light powers. Match all three white responses and preserve total power weight.
            w = p['radiance'][j]
            power = np.linalg.solve(np.vstack([w[basis].T, np.ones(4)]), np.r_[w[led], 1.])
            assert power.min() > 0 and np.isclose(power.sum(), 1.)
            new_white = w[basis].T @ power
            assert np.max(np.abs(new_white - w[led])) < 1e-12
            white = norm3(w[led])
            first, pos1 = neutral_reference(xyz[led])
            second, pos2 = neutral_reference(xyz[basis].T @ power)

            # Undo the archive's per-channel neutral division before mixing light.
            linear = p['surfaces'][j] * w[:, None, :]
            x = linear[led]
            y = np.einsum('i,ijk->jk', power, linear[basis])
            # Control 1. Keep all physical surface identities fixed and compare the signals.
            # Use green-normalised chromaticity for a comparison independent of brightness.
            ratio = norm3(x) / norm3(y)
            difference = 100 * np.expm1(np.abs(np.log(ratio)).max(1))
            for k, patch in enumerate(PATCHES):
                chart.append(dict(model=model, patch=patch, ledRG=x[k,0]/x[k,1], ledBG=x[k,2]/x[k,1],
                                  mixRG=y[k,0]/y[k,1], mixBG=y[k,2]/y[k,1],
                                  maxRatioDifferencePct=difference[k]))

            # Control 2. Eight unknown surfaces, each a nonnegative blend of the eight bases.
            # Constrain all three linear channels AND each row sum. No negative spectra.
            a = .75 * np.eye(8) + .25 / 8
            linear_led = a @ x
            constraints = np.vstack([y.T, np.ones(8)])
            correction = (linear_led - a @ y) @ np.linalg.pinv(constraints)[:, :3].T
            b = a + correction
            assert np.all(b > 0) and np.max(abs(b.sum(1)-1.)) < 1e-12
            assert np.max(abs(b @ y - linear_led)) < 1e-12
            native1 = balanced(linear_led / w[led]) * white
            native2 = balanced((b @ y) / new_white) * norm3(new_white)
            error = float(np.max(abs(native1-native2)))
            assert error < 1e-12
            codes = [np.floor(arr * 16339 + .5).astype(int) for arr in (native1, native2)]
            assert np.array_equal(*codes)
            assert np.unique(codes[0][270:],axis=0).shape[0] == 8
            assert np.min(codes[0]) > 100 and np.max(codes[0]) <= 13499
            # The two inputs now provide the same 600 integer RGB blocks at identical Bv.
            prepared = prepare(p['cm'], white)
            left, first_rule = audit(prepared, native1)
            right, second_rule = audit(prepared, native2)
            assert first_rule == second_rule
            for key in left:
                assert np.array_equal(left[key]['classes'],right[key]['classes'])
                assert left[key]['end'] == right[key]['end']
            results.append(dict(model=model, **dict(zip(LAMPS,power)), classLED=first, classMixture=second,
                                greyLEDx=pos1[0], greyLEDy=pos1[1], greyMixX=pos2[0], greyMixY=pos2[1],
                                greyDisagreements=270 * int(first != second), identicalBlocks=600,
                                minSurfaceWeight=b.min(), maxRawDelta=f"{error:.2e}",
                                bluePatchPct=difference[0], yellowPatchPct=difference[3]))
    return results, chart


def main():
    if not __debug__:
        raise SystemExit('Use Python without -O.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', type=Path)
    args = cli.parse_args()
    summary, chart = signals()
    for name, rows in [('matched.csv', summary), ('fixed_surfaces.csv', chart)]:
        table((args.write or DATA) / name, rows, args.write is not None)
    count = sum(s['classLED'] != s['classMixture'] for s in summary)
    print(f"{count}/{len(summary)} source assumptions have different reference grey classes at identical inputs.")


if __name__ == '__main__':
    main()
