"""Offline 30 × 20 no-flash estimator. Read published constants from the app patch.
The virtual module here is a fixed project reference. No camera files are required.
"""
from functools import lru_cache
from pathlib import Path
import re
import struct
import numpy as np

ROOT = Path(__file__).resolve().parent
PATCH = ROOT.parents[1] / "patches/autowhite424/source.patch"

def fields():
    source = PATCH.read_text(encoding="utf-8")
    result = {}
    for key in ("DEFAULT_X", "DEFAULT_Y", "BRIGHT", "CLAMP", "ZONE_ROW", "ZONE_X",
                "ZONE_Y", "ZONE_CLASS", "M9_CM_A", "M9_CM_D65"):
        match = re.search(r"\b" + key + r"\s*=\s*\{([^;]*)\};", source)
        if not match:
            raise ValueError(f"Missing app constant {key} in {PATCH}")
        real = key.startswith("M9_CM_")
        arr = np.array(re.findall(r"-?(?:\d*\.\d+|\d+)", match[1]), dtype=float if real else int)
        result[key] = arr.reshape(7, 8) if key == "BRIGHT" else arr
    return result

APP = fields()
M9 = np.stack([APP["M9_CM_D65"], APP["M9_CM_A"]]).reshape(2, 3, 3)

def limit(x,y):
    # 1.216 static no-flash limit, integers divide towards zero and shift arithmetically.
    if x<=150:
        if y<=125:return 150,125
        if y<=125+((int((85<<6)/-150)*(x-150))>>6):return 150+int(-150*(y-125)/85),y
    elif y<=125:
        edge=125+((int((-125<<6)/80)*(x-150))>>6)
        if y<=edge:return x,edge
    return x,y
def target(x,y):
    # Virtual M9 module defined in M9AutoWhite424. Per-device calibration remains unknown.
    ra,rb=[round(4096*(.945454964-.001626083*j)) for j in (300,185)]
    ba,bb=[round(4096*(.246588707+.002059957*j)) for j in (280,149)]
    kr=int(((ra-rb)<<8)/115);kb=int(((ba-bb)<<8)/131)
    r=rb+(((x-185)*kr)>>8);b=bb+(((y-149)*kb)>>8)
    return np.array([16384./((1<<26)//r),1.,16384./((1<<26)//b)])


def block():
    a=APP
    b=bytearray(3528)
    def put(offset,t,items):
        seq=list(map(int,items));struct.pack_into('<'+str(len(seq))+t,b,offset,*seq)
        return offset+struct.calcsize(t)*len(seq)
    put(2,'h',[300,185,280,149,120,20,35])
    put(0x10,'h',a['DEFAULT_X']);put(0x38,'h',a['DEFAULT_Y'])
    put(0x60,'h',a['BRIGHT'].T.ravel())
    put(0x1d6,'h',[50,80,90])
    put(0x1dc,'h',a['CLAMP'])
    offset=put(0x208,'i',[len(a['ZONE_X'])])
    for k in ('ZONE_ROW','ZONE_X','ZONE_Y','ZONE_CLASS'):
        offset=put(offset,'i',a[k])
    return b

def tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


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

        self.counts=(len(recs),share0)
        self.statistics = dict(count=count,weight=weight,means=mean,blend=f,records=recs)
        return (bx,by),limit(bx,by)

def instrument():
    a=Estimator(block(),[1]*8)
    a.ra,a.ba,a.rb,a.bb=1874,3373,2640,2267
    return a
ENGINE = instrument()
ENGINE.position = lru_cache(maxsize=50000)(ENGINE.position)
ENGINE.zone = lru_cache(maxsize=50000)(ENGINE.zone)

def evaluate(raw, bv=358):
    """Return (unlimited position, limited position, class per block), retaining rejections."""
    if raw.shape != (600, 3) or not np.isfinite(raw).all():
        raise ValueError("Expected 600 finite linear RGB triples")
    q = np.floor(np.clip(raw * 16339 + .5, 0, 65535)).astype(int)
    usable = (q.min(1) > 100) & (q.max(1) <= 13499)
    pre, end = ENGINE.run(q.tolist(), int(bv), 100)
    group = np.full(len(q), -1, dtype=np.int8)
    group[usable] = [v[2] for v in ENGINE.statistics["records"]]
    return pre, end, group
