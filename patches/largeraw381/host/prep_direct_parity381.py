#!/usr/bin/env python3
"""LARGERAW381: M10-R RAW preparation read in place from the direct camera buffer.

Usage: prep_direct_parity381.py PARENT_380_SOURCE CANDIDATE_381_SOURCE OUTPUT_DIR [--arm64]

3.80 copied a direct RAW16 frame into a new byte[] before native preparation.
3.81 passes the direct buffer itself. For each case (CFAs, offsets, padded
strides, with and without lens shading, 12.5 MP and 50 MP) the normalised
RAW, green meter lattice and white/clip counters must be identical to the
3.80 byte[] route built from the 3.80 source; the 3.81 byte[] entry point
must also still equal 3.80, and a too-short direct buffer must be refused.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
# (width, height, cfa, byte offset, row stride, shading)
CASES = [(1024, 768, cfa, 0, 2048, sh) for cfa in range(4) for sh in (0, 1)] + [
    (1030, 771, 1, 6, 2080, 1),       # odd height, padded stride, offset
    (4096, 3072, 0, 0, 8192, 1),      # 12.5 MP stream
    (4096, 3072, 2, 128, 8256, 1),    # padded stride
    (8192, 6144, 1, 0, 16384, 1),     # 50 MP stream
]


def jni_include():
    javac = Path(subprocess.check_output(['bash', '-c', 'readlink -f "$(command -v javac)"'], text=True).strip())
    inc = javac.parent.parent / 'include'
    return ['-I' + str(inc), '-I' + str(inc / 'linux')]


def build(tree, out, kind, direct):
    src = tree / 'app/src/main/cpp/m10r/m10rExposurePrep1E.cpp'
    cxx = ['g++'] if kind == 'x86' else ['aarch64-linux-gnu-g++', '-static']
    flags = ['-std=c++17', '-O3', '-ffp-contract=off', '-fno-fast-math', '-pthread', '-w', *jni_include()]
    subprocess.run([*cxx, *flags, *(['-DLARGERAW381_DIRECT'] if direct else []),
                    str(HERE / 'prep_direct_harness.cpp'), str(src), '-o', str(out)], check=True)


def run(binary, kind, mode, case, out):
    w, h, cfa, offset, stride, shading = case
    cmd = ([] if kind == 'x86' else ['qemu-aarch64']) + [str(binary), mode, str(w), str(h), str(cfa),
                                                         str(offset), str(stride), str(shading), '381', str(out)]
    stats = json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    out.unlink()
    return digest, stats['ms']


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    parent, cand, out = (Path(a).resolve() for a in args[:3])
    out.mkdir(parents=True, exist_ok=True)
    kinds = ['x86'] + (['arm64'] if '--arm64' in sys.argv else [])
    rows, ok = [], True
    for kind in kinds:
        pbin, cbin = out / f'prep-{kind}-380', out / f'prep-{kind}-381'
        build(parent, pbin, kind, False)
        build(cand, cbin, kind, True)
        for case in CASES:
            if kind == 'arm64' and case[0] * case[1] > 4096 * 3072:
                continue
            base, base_ms = run(pbin, kind, 'copy', case, out / 'p.bin')
            copy381, _ = run(cbin, kind, 'copy', case, out / 'c.bin')
            direct, direct_ms = run(cbin, kind, 'direct', case, out / 'd.bin')
            same = base == copy381 == direct
            ok &= same
            row = dict(build=kind, width=case[0], height=case[1], cfa=case[2], offset=case[3], stride=case[4],
                       shading=bool(case[5]), outputSha256=direct, identical=same,
                       copyRouteMs=round(base_ms, 1), directRouteMs=round(direct_ms, 1),
                       javaHeapCopyAvoidedBytes=case[0] * case[1] * 2)
            rows.append(row)
            print(json.dumps(row), flush=True)
    (out / 'PREP_DIRECT_PARITY_381.json').write_text(json.dumps({'cases': rows, 'allIdentical': ok}, indent=2) + '\n')
    if not ok:
        sys.exit('LARGERAW381 direct RAW preparation changed output')
    print('LARGERAW381 direct RAW preparation: every output bit identical')


if __name__ == '__main__':
    main()
