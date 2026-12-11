"""Model of the M9 firmware 1.216 auto white estimator (0xab7bc), run on real M9 RAW block statistics.

Reads a hash-verified decrypted 1.216 image that the user supplies; nothing from it is written to
the repository. Rebuilds the white balance parameter block (object+0x4300) and the fallback
reference record with wb_preset_kelvin_trace.py, then runs the eleven estimation stages
(0xa9af4 ... 0xab1e8), the no-flash outside-block blend and the clamp 0xab3f0 on 30 x 20 block
means of each RAW given with --raw, and compares the result with the white that camera chose
(its AsShotNeutral).

A RAW is given as NAME.json next to NAME.raw16: little-endian uint16 RGGB samples, width x height,
and a JSON object with width, height, black (list, first used), neutral (AsShotNeutral R, G, B),
iso, exposureNs and aperture. Prints a JSON report.

Not modelled: the temporal smoothing between live frames, the flash branch (0xab2b0), and each
camera's own calibration record (the firmware fallback record is used instead).
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from m9_sharpness_gateb_control_trace import FW_SHA, BF_SHA, walk
from wb_preset_kelvin_trace import FALLBACK_REFS, PARAMS, disassemble, interpret, tdiv

# Stage 4 (0xaa03c): brightness weight tables, seven columns of 14 bytes from block+0x60:
# peak weight, then breakpoints b0..b5, then the end weight (all /256: weight units and APEX EV).
TABLES = (0x60, 0x6e, 0x7c, 0x8a, 0x98, 0xa6, 0xb4, 0xc2)
TABLE_COLUMN = {1: 0, 3: 1, 6: 2, 7: 3, 5: 3, 8: 4, 9: 5}   # any other class: column 6
WEIGHTED = (7, 3, 9, 8, 6, 1, 10, 5)                         # stage 9 order; one slot is always 0
SHARED = (1, 3, 6, 7, 8, 9, 10, 13, 12, 4, 5, 11)            # classes counted in the share total


class Estimator:
    def __init__(self, blk, refs):
        self.blk = blk
        h = self.h
        self.c = h(2), h(4), h(6), h(8)
        ga, gb = refs[2] + refs[3], refs[6] + refs[7]
        self.ra, self.ba = tdiv(refs[0] << 13, ga), tdiv(refs[1] << 13, ga)
        self.rb, self.bb = tdiv(refs[4] << 13, gb), tdiv(refs[5] << 13, gb)
        # Stage 3 zone map (lookup 0xa9e14): N x-bins, row starts, x bounds, y bounds, class bytes.
        i32 = lambda o: struct.unpack_from('<i', blk, o)[0]
        n = i32(0x208)
        self.rowstart = [i32(0x20c + 4 * i) for i in range(n + 1)]
        m = self.rowstart[n]
        xa = 0x20c + 4 * n + 4
        self.xaxis = [i32(xa + 4 * i) for i in range(n)]
        ya = xa + 4 * n
        self.ybound = [i32(ya + 4 * k) for k in range(m)]
        self.classes = [struct.unpack_from('<b', blk, ya + 4 * m + 4 * k)[0] for k in range(m)]

    def h(self, off):
        return struct.unpack_from('<h', self.blk, off)[0]

    @staticmethod
    def first_gt(arr, v):  # 0xa9dc0
        if v < 0 or not v < arr[-1]:
            return -1
        lo, hi = 0, len(arr) - 1
        while lo <= hi:
            mid = (lo + hi) >> 1
            if v < arr[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        return lo

    def zone(self, x, y):
        i = self.first_gt(self.xaxis, x)
        if i < 0:
            return 0
        s, e = self.rowstart[i], self.rowstart[i + 1]
        j = self.first_gt(self.ybound[s:e], y)
        return 0 if j < 0 else self.classes[s + j]

    def position(self, r, g, b):  # stage 2 (0xa9c14), G1 = G2 = g
        c1, c2, c3, c4 = self.c
        gs = 2 * g if g > 0 else 10
        rq, bq = tdiv(r << 13, gs), tdiv(b << 13, gs)
        return (c2 + tdiv((rq - self.rb) * (c1 - c2), self.ra - self.rb),
                c4 + tdiv((bq - self.bb) * (c3 - c4), self.ba - self.bb))

    def neutral(self, x, y):  # 0xab588
        c1, c2, c3, c4 = self.c
        kr, kb = tdiv((self.ra - self.rb) << 8, c1 - c2), tdiv((self.ba - self.bb) << 8, c3 - c4)
        return (self.rb + (((x - c2) * kr) >> 8)) / 4096, (self.bb + (((y - c4) * kb) >> 8)) / 4096

    def position_of_neutral(self, rg, bg):
        c1, c2, c3, c4 = self.c
        return (c2 + (rg * 4096 - self.rb) * (c1 - c2) / (self.ra - self.rb),
                c4 + (bg * 4096 - self.bb) * (c3 - c4) / (self.ba - self.bb))

    def brightness_weight(self, cls, bv):  # stage 4 (0xaa03c), literal
        col = TABLE_COLUMN.get(cls, 6)
        wpk, b0, b1, b2, b3, b4, b5, wend = (self.h(t + 2 * col) for t in TABLES)
        if not b0 < bv:
            return 0
        if bv < b1:
            return ((bv - b0) * tdiv(wpk, b1 - b0)) >> 8
        if not b2 < bv:
            return wpk >> 8
        if not b3 < bv:
            return (wpk - (bv - b2) * tdiv(wpk, b3 - b2)) >> 8
        if not b4 < bv:
            return 0
        if b5 < bv:
            return wend >> 8
        return (wend - (bv - b4) * tdiv(wend, b5 - b4)) >> 8   # end weight -> 0 over (b4, b5]

    def area_weight(self, share):  # stage 7 (0xaa768 with block+0xa, +0xc, +0xe)
        x1, x0, p = self.h(0xa), self.h(0xc), self.h(0xe)
        if x1 <= x0 or p <= 0 or p > 99 or share == 0 or share > 100:
            return 0
        if share <= p:
            return tdiv(share * x0, p)
        return x0 + (((share - p) * tdiv((x1 - x0) << 8, 100 - p)) >> 8)

    def run(self, blocks, bv, dark=100, saturated=13499):
        h = self.h
        recs = []
        for r, g, b in blocks:                                    # stage 1 (0xa9af4)
            if min(r, g, b) <= dark or max(r, g, b) > saturated:
                continue
            x, y = self.position(r, g, b)                         # stage 2
            recs.append((x, y, self.zone(x, y)))                  # stage 3 (0xa9ef4)
        bright = {c: self.brightness_weight(c, bv) for c in WEIGHTED}
        mean, count = {}, {}
        for c in range(14):                                       # stages 5-6 (0xaa368, 0xaa5a0)
            sel = [(x, y) for x, y, k in recs if k == c]
            n = count[c] = len(sel)
            dx, dy = h(0x10 + 2 * c), h(0x38 + 2 * c)
            if c == 9 or n == 0:
                mean[c] = (dx, dy)
            elif n > 10:
                mean[c] = (tdiv(sum(p[0] for p in sel), n), tdiv(sum(p[1] for p in sel), n))
            else:
                mean[c] = (tdiv(dx * (10 - n) + tdiv(sum(p[0] for p in sel), n) * n, 10),
                           tdiv(dy * (10 - n) + tdiv(sum(p[1] for p in sel), n) * n, 10))
        total = sum(count[c] for c in SHARED)
        a = {c: self.area_weight(tdiv(count[c] * 100, total) if total else 0) for c in SHARED}   # stage 7
        adjust = {                                                # stage 8 (0xaa974)
            7: a[4] - a[13] - a[12] - ((a[1] + a[3] + a[9] + a[10] + a[11]) >> 1),
            3: a[12] - (a[4] >> 1) - 2 * a[8] - a[7] - 3 * (a[9] + a[10] + a[11]),
            9: -a[4] - 5 * (a[1] + a[3] + a[12] + a[13]),
            8: (a[6] >> 1) + 2 * a[4] - a[3] - a[1] + 2 * a[11] - a[12] - a[13] + (a[7] >> 2),
            6: -a[10],
            1: a[13] - a[4] - 2 * (a[8] + a[10]) - 4 * a[9] - a[7] - 3 * a[11],
            10: -a[4] - a[7] - (a[6] >> 1) - a[1] - a[12] - a[13] - 2 * (a[3] + a[11]),
            5: (a[3] >> 1) + (a[7] >> 1) + (a[12] >> 1) - a[8] - 4 * (a[10] + a[9] + a[13] + a[11])}
        weight = {}
        for c in WEIGHTED:                                        # stage 9 (0xaab6c)
            s = a[c] + adjust[c]
            w = bright[c] + s if s > 0 else (bright[c] // 2 + s if bright[c] > 0 else bright[c] + s)
            weight[c] = max(w, 0)
        wsum = sum(weight.values())
        if wsum == 0:                                             # stage 10 (0xaaf64)
            ex, ey = h(0x1c), h(0x44)
        else:
            ex = tdiv(sum(weight[c] * mean[c][0] for c in WEIGHTED), wsum)
            ey = tdiv(sum(weight[c] * mean[c][1] for c in WEIGHTED), wsum)
        allv = count[0] + total                                   # stage 11 (0xab1e8)
        share0 = tdiv(count[0] * 100, allv) if allv else 0
        fmax, lo, hi = h(0x1d6), h(0x1d8), h(0x1da)
        f = 0 if share0 < lo else (((share0 - lo) * tdiv(fmax << 8, hi - lo)) >> 8 if share0 <= hi else fmax)
        bx = tdiv((100 - f) * ex, 100) + tdiv(mean[0][0] * f, 100)   # no-flash branch of 0xab7bc
        by = tdiv((100 - f) * ey, 100) + tdiv(mean[0][1] * f, 100)
        bx, by = min(max(bx, ex - 90), ex + 90), min(max(by, ey - 50), ey + 50)
        p0, p1, p2 = (h(0x1dc), h(0x1de)), (h(0x1e0), h(0x1e2)), (h(0x1e4), h(0x1e6))   # clamp 0xab3f0
        cx, cy = float(bx), float(by)
        if cx < p1[0] and cy < p1[1]:
            cx, cy = p1
        elif cx < p1[0] and cy < p0[1] + (p1[1] - p0[1]) * (cx - p0[0]) / (p1[0] - p0[0]):
            cx = p0[0] + (p1[0] - p0[0]) * (p0[1] - cy) / (p0[1] - p1[1])
        elif cx >= p1[0] and cy < p1[1] + (p2[1] - p1[1]) * (cx - p1[0]) / (p2[0] - p1[0]):
            cy = p1[1] + (p2[1] - p1[1]) * (cx - p1[0]) / (p2[0] - p1[0])
        return dict(estimate=[ex, ey], final=[cx, cy], valid_blocks=len(recs), outside_share=share0,
                    counts={c: n for c, n in count.items() if n}, weights={c: w for c, w in weight.items() if w})


def block_means(raw_path, meta, nx=30, ny=20):
    import numpy as np
    w, hgt = meta['width'], meta['height']
    img = np.fromfile(raw_path, dtype='<u2').reshape(hgt, w).astype(np.float64) - meta['black'][0]
    r, g, b = img[0::2, 0::2], (img[0::2, 1::2] + img[1::2, 0::2]) / 2, img[1::2, 1::2]
    hh, ww = r.shape
    out = []
    for j in range(ny):
        for i in range(nx):
            sl = (slice(j * hh // ny, (j + 1) * hh // ny), slice(i * ww // nx, (i + 1) * ww // nx))
            out.append((int(r[sl].mean()), int(g[sl].mean()), int(b[sl].mean())))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--firmware', type=Path, required=True)
    ap.add_argument('--objdump', type=Path, required=True)
    ap.add_argument('--raw', type=Path, nargs='*', default=[], help='NAME.json files (NAME.raw16 beside each)')
    a = ap.parse_args()
    fw = a.firmware.read_bytes()
    assert hashlib.sha256(fw).hexdigest() == FW_SHA
    bf = {p: b for p, _, b in walk(fw)}['BF547']
    assert hashlib.sha256(bf).hexdigest() == BF_SHA
    refs = struct.unpack('<8H', interpret(disassemble(a.objdump, bf, *FALLBACK_REFS)))
    est = Estimator(interpret(disassemble(a.objdump, bf, *PARAMS)), refs)
    assert len(est.blk) == 0x20c + 4 * (len(est.rowstart) + len(est.xaxis) + 2 * len(est.ybound)), 'zone map size'
    photos = []
    for jf in a.raw:
        meta = json.loads(jf.read_text())
        bv = round(256 * (math.log2(meta['aperture'] ** 2) + math.log2(1e9 / meta['exposureNs'])
                          - math.log2(meta['iso'] / 3.125)))
        res = est.run(block_means(jf.with_suffix('.raw16'), meta), bv)
        rg, bg = meta['neutral'][0] / meta['neutral'][1], meta['neutral'][2] / meta['neutral'][1]
        photos.append(dict(name=jf.stem, bv=bv / 256, camera_position=est.position_of_neutral(rg, bg),
                           camera_neutral_rg_bg=[rg, bg], model_neutral_rg_bg=est.neutral(*map(round, res['final'])),
                           **res))
    print(json.dumps(dict(schema='m9.wb_auto_estimator.v1', firmware_sha256=FW_SHA, photos=photos), indent=1))


if __name__ == '__main__':
    main()
