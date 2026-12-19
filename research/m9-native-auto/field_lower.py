"""Sample the same lower band across outdoor exposures. Gain is a replay control only."""
import argparse
import json
from pathlib import Path
import numpy as np
from field_measure import readjpeg
from field_raw import samples, header, superpixels, lab, inputs, load_renderer, Standard, compile_look
from simulate import table


def run(args):
    meta = inputs(args.archive)
    core = load_renderer(args.archive, args.firmware)
    std = Standard(core, args.replay)
    look = compile_look()
    # 12 by 36 evenly spaced 32x32 Bayer tiles. Camera orientation is 90 degrees CW.
    v, u = np.meshgrid(np.arange(12), np.arange(36), indexing='ij')
    y = (np.rint(96 * (.05 + .9 * (u.ravel() + .5) / 36) - .5)).astype(int) * 32
    x = (np.rint(128 * (.6 + .19 * (v.ravel() + .5) / 12) - .5)).astype(int) * 32
    assert len(set(zip(y, x))) == 432
    files = sorted(args.folder.glob('*.dng'))
    assert len(files) == 18
    for i, f in enumerate(files[2:], 3):
        r = json.loads((args.folder / (f.stem + '_M9_PRIMARY.json')).read_bytes())['renderer']
        saved = readjpeg(args.folder / (f.stem + '_A_Current.jpg'))['lab']
        ref = np.rot90(saved, 1)[(y // 8)[:, None, None] + np.arange(4)[None, :, None],
                                   (x // 8)[:, None, None] + np.arange(4)[None, None, :], 0]
        q = np.array([r['m9Compare466']['A_neutral' + k] for k in 'RGB'])
        d = header(f)
        assert np.max(abs(q - d[50728])) < 1e-6
        p = superpixels(samples(f, d), np.stack([y, x])).reshape(-1, 3)
        m = core.matrix(q, *meta)[0]['current']
        linear = (p / q) @ m.T
        row = dict(id=i, tiles=len(x), jpegL=np.median(ref))
        for key, gain in [('baseL', 1.), ('halfL', np.sqrt(2)), ('oneL', 2.)]:
            rgb, baseline, _ = std.pack(linear * gain)
            assert np.array_equal(look(rgb, 0), baseline)
            row[key] = lab(look(rgb, 2))[0]
        yield row


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('folder', 'out', 'archive', 'firmware', 'replay'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--write', action='store_true')
    a = p.parse_args()
    table(a.out / 'field_lower.csv', list(run(a)), a.write)
