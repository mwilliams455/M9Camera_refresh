"""Recover how M9 firmware 1.216 turns a white balance preset or Kelvin setting into gains.

Reads a hash-verified decrypted 1.216 image that the user supplies; nothing from it is written
to the repository. Disassembles two straight-line BF547 routines that fill the white balance
objects with constants, rebuilds those objects, and applies the recovered estimate-to-gain
formula (0xab588) to the preset and Kelvin positions. Also checks the auto white balance's
final step (0xab7bc: the blend with the outside blocks' mean, then the clamp 0xab3f0) and reports the
clamp's boundary. Prints a JSON report.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from m9_sharpness_gateb_control_trace import FW_SHA, BF_SHA, walk

BASE = 0x20000                      # BF547 runtime address = file offset + 0x20000
FALLBACK_REFS = (0xabd08, 0xabd78)  # writes the 16-byte reference pair when the stored record fails
PARAMS = (0xabd78, 0xafa22)         # writes the parameter block at object+0x4300
AUTO = (0xab7bc, 0xaba68)           # auto white balance: copies the clamp, smooths, clamps, gains
CLAMP = (0xab3f0, 0xab588)          # clamps the auto white position to a two-segment boundary
# Preset jump table at 0xf10a4 (dispatch 0xaba68, mode 1): slot -> (R position, B position) offsets.
SLOTS = {'Daylight': (0x1f2, 0x200), 'Cloudy': (0x1f8, 0x206), 'Shade': (0x1f6, 0x204),
         'Tungsten': (0x1ec, 0x1fa), 'Fluorescent 1': (0x1ee, 0x1fc),
         'Fluorescent 2': (0x1f0, 0x1fe), 'Flash': (0x1f4, 0x202)}
# Public darktable data/wb_presets.json, Leica M9 (one camera's recorded multipliers R, B).
DARKTABLE = {'Tungsten': (1.321288, 2.077024), 'Fluorescent 1': (1.673827, 1.855043),
             'Fluorescent 2': (2.224852, 1.388), 'Daylight': (2.013733, 1.364869),
             'Flash': (1.980652, 1.331111), 'Cloudy': (2.146728, 1.252197),
             'Shade': (2.249268, 1.179015)}


def kelvin_steps():
    steps, k = [], 2000
    for _ in range(63):
        steps.append(k)
        k += 100 if k < 5000 else 200 if k < 8000 else 300
    return steps


def disassemble(objdump, bf, start, end):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'code.bin'
        p.write_bytes(bf[start - BASE:end - BASE])
        text = subprocess.check_output([str(objdump), '-D', '-b', 'binary', '-m', 'bfin',
                                        f'--adjust-vma={start:#x}', str(p)], text=True)
    out = []
    for line in text.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\s+(?:[0-9a-f]{2} )+\s*\t(.+)', line)
        if m:
            out.append(m[2].split('/*')[0].strip().rstrip(';'))
    return out


def interpret(lines):
    """Constant loads into R/P/M/I/B registers and byte/word stores at P2 = argument."""
    regs, mem = {}, {}
    for ins in lines:
        if ins in ('LINK 0x0', 'UNLINK', 'RTS', 'NOP') or ins.startswith(('[--SP]', '(R7')):
            continue
        if ins == 'P2 = R0':
            continue
        m = re.fullmatch(r'([RPMIBL][0-7]) = (-?0x[0-9a-f]+) \((X|Z)\)', ins)
        if m:
            regs[m[1]] = int(m[2], 16)
            continue
        m = re.fullmatch(r'([RPMIBL][0-7]) = ([RPMIBL][0-7])', ins)
        if m and m[2] in regs:
            regs[m[1]] = regs[m[2]]
            continue
        m = re.fullmatch(r'([BW])\[P2(?: \+ (0x[0-9a-f]+))?\] = (R[0-7])', ins)
        if m and m[3] in regs:
            off = int(m[2], 16) if m[2] else 0
            for k in range(1 if m[1] == 'B' else 2):
                mem[off + k] = (regs[m[3]] >> (8 * k)) & 0xff
            continue
        raise ValueError('unhandled instruction: ' + ins)
    return bytes(mem.get(i, 0) for i in range(max(mem) + 1))


def tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--firmware', type=Path, required=True)
    ap.add_argument('--objdump', type=Path, required=True)
    a = ap.parse_args()
    fw = a.firmware.read_bytes()
    assert hashlib.sha256(fw).hexdigest() == FW_SHA
    bf = {p: b for p, _, b in walk(fw)}['BF547']
    assert hashlib.sha256(bf).hexdigest() == BF_SHA
    table = struct.unpack_from('<7I', bf, 0xf10a4 - BASE)
    assert [hex(x) for x in table] == ['0xabc26', '0xabc46', '0xabc66', '0xabc86', '0xabca6', '0xabcc6', '0xabce6']
    refs = struct.unpack('<8H', interpret(disassemble(a.objdump, bf, *FALLBACK_REFS)))
    blk = interpret(disassemble(a.objdump, bf, *PARAMS))
    h = lambda o: struct.unpack_from('<h', blk, o)[0]
    c1, c2, c3, c4 = h(2), h(4), h(6), h(8)
    ga, gb = refs[2] + refs[3], refs[6] + refs[7]
    ra, ba = tdiv(refs[0] << 13, ga), tdiv(refs[1] << 13, ga)
    rb, bb = tdiv(refs[4] << 13, gb), tdiv(refs[5] << 13, gb)
    kr, kb = tdiv((ra - rb) << 8, c1 - c2), tdiv((ba - bb) << 8, c3 - c4)

    def neutral(v1, v2):  # 0xab588: per-channel line through the camera's two reference whites (Q12)
        return (rb + (((v1 - c2) * kr) >> 8)) / 4096, (bb + (((v2 - c4) * kb) >> 8)) / 4096

    presets = {n: dict(position=[h(o1), h(o2)], fallback_neutral_rg_bg=neutral(h(o1), h(o2)))
               for n, (o1, o2) in SLOTS.items()}
    # Each real camera's preset neutrals must lie on one line per channel against these positions.
    pos = {n: presets[n]['position'] for n in SLOTS}
    def fit_err(rec):
        errs = []
        for ch in (0, 1):
            v = [pos[n][ch] for n in rec]; y = [rec[n][ch] for n in rec]
            n0, n1 = min(range(len(v)), key=v.__getitem__), max(range(len(v)), key=v.__getitem__)
            s = (y[n1] - y[n0]) / (v[n1] - v[n0])
            errs.append(max(abs(y[i] - (y[n0] + s * (v[i] - v[n0]))) for i in range(len(v))))
        return errs
    darktable = {n: (1 / r, 1 / b) for n, (r, b) in DARKTABLE.items()}
    lenstip = {'Tungsten': (0.7129, 0.4609), 'Daylight': (0.4692, 0.7193), 'Shade': (0.4207, 0.8377)}
    kelvin = [dict(menu=k, position=[h(0xd6 + 2 * i), h(0x156 + 2 * i)],
                   fallback_neutral_rg_bg=neutral(h(0xd6 + 2 * i), h(0x156 + 2 * i)))
              for i, k in enumerate(kelvin_steps())]
    # Auto white: 0xab7bc copies six halfwords at block+0x1dc into its state (+0x152..+0x15d),
    # blends the estimate with this picture's mean outside the zones (percent weight), by at most
    # 90 (R) and 50 (B) positions, then 0xab3f0 pushes any estimate below the polyline
    # (c0, c1) -> (c2, c3) -> (c4, c5) back onto it before 0xab588 turns it into gains.
    auto = disassemble(a.objdump, bf, *AUTO)
    for src, dst in zip(range(0x1dc, 0x1e8), range(0x152, 0x15e)):
        assert f'R{0 if src % 2 else 1} = B[P4 + {src:#x}] (Z)' in auto, src
        assert f'B[P5 + {dst:#x}] = R0' in auto, dst
    for limit in ('R3 = 0x5a (X)', 'R3 = 0x32 (X)'):
        assert limit in auto, limit
    assert 'CALL 0x0xab3f0' in auto and 'CALL 0x0xab588' in auto
    clamp = disassemble(a.objdump, bf, *CLAMP)
    for off in range(0x152, 0x15e):
        assert any(f'B[P5 + {off:#x}] (Z)' in ins for ins in clamp), off
    auto_clamp = [h(o) for o in range(0x1dc, 0x1e8, 2)]
    auto_clamp_points = [auto_clamp[0:2], auto_clamp[2:4], auto_clamp[4:6]]
    report = dict(schema='m9.wb_preset_kelvin_trace.v2', firmware_sha256=FW_SHA, bf547_sha256=BF_SHA,
                  reference_positions=dict(r=[c1, c2], b=[c3, c4]),
                  fallback_reference_record=list(refs),
                  fallback_reference_neutrals=dict(a=[ra / 4096, ba / 4096], b=[rb / 4096, bb / 4096]),
                  presets=presets, kelvin=kelvin,
                  auto_white=dict(step_limit_positions=dict(r=90, b=50), clamp_polyline=auto_clamp_points,
                                  clamp_polyline_fallback_neutral_rg_bg=[neutral(*v) for v in auto_clamp_points]),
                  line_fit_max_error=dict(darktable_camera=fit_err(darktable), lenstip_2009_camera=fit_err(lenstip)))
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
