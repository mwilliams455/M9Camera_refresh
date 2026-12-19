"""Check requested vs recorded exposure and test available RAW highlight headroom."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from twin_dng import header
from simulate import table


def exposure(folder):
    files = sorted(folder.glob('*.dng'))
    assert len(files) == 18
    for i, f in enumerate(files, 1):
        r = json.loads((folder / (f.stem + '_M9_PRIMARY.json')).read_bytes())['renderer']
        plan = r['toneBound1A']['exposurePlan1A']
        assert plan['plannedExposureNs'] == r['captureExposureTimeNs']
        assert plan['plannedIso'] == r['captureIso']
        assert plan['userEvAppliedOnceInPhysicalPlan']
        assert r['toneBound1A']['tc20Retired412']
        assert r['effectiveRenderGainAfterRepresentationScale'] == 1
        a = plan['allocation2G']
        ratio = a['intended']['targetEnergyIsoNs'] / a['reference']['targetEnergyIsoNs']
        aim = np.log2(ratio)
        if plan['userEv'] != 0:
            assert plan['autoReason'] == 'manual_EV_holds_auto_baseline'
            assert abs(aim - plan['userEv'] - plan['autoEv']) < 0.0001
        d = header(f)
        assert (d[256], d[257], d[258], d[259], d[279]) == (4096, 3072, 16, 1, 25165824)
        assert list(d[33422]) == [0, 1, 1, 2] and len(set(d[50714])) == 1
        raw = np.memmap(f, mode='r', dtype='<u2', offset=int(d[273]), shape=(3072, 4096))
        black, white = float(d[50714][0]), float(d[50717])
        # Max among four adjacent CFA samples, before shading or white balance.
        peaks = np.maximum.reduce([raw[dy::2, dx::2] for dy in range(2) for dx in range(2)])
        def hit(ev):
            return 100 * np.mean(peaks >= black + (white - black) / np.exp2(ev))
        # Statistics for the final JPEG are full resolution, before any IDCT reduction.
        with Image.open(folder / (f.stem + '_A_Current.jpg')) as im:
            assert im.mode == 'RGB'
            rgb = np.asarray(im)
            black3 = 100 * (rgb.max(axis=2) <= 5).mean()
            white3 = 100 * (rgb.min(axis=2) >= 250).mean()
            any_high = 100 * (rgb.max(axis=2) >= 250).mean()
            del rgb
        yield dict(id=i, userEV=plan['userEv'], autoEV=plan['autoEv'], targetEV=aim,
                   match=1, rawNow=hit(0), rawThird=hit(1/3), rawTwoThirds=hit(2/3),
                   rawOne=hit(1), dark3=black3, bright3=white3, brightAny=any_high)


if __name__ == '__main__':
    table(Path(sys.argv[2]) / 'field_exposure.csv', list(exposure(Path(sys.argv[1]))),
          '--write' in sys.argv)
