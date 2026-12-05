#!/usr/bin/env python3
"""LARGERAW381: M9 AMaZE band-window input and early noise-plane release change no output bit.

Usage: m9_window_parity381.py PARENT_380_SOURCE CANDIDATE_381_SOURCE OUTPUT_DIR [--arm64]

Builds colourtrial1c (phase noise + AMaZE, libm9color.so's photographic path) from
both trees into m9_window_harness.cpp and compares RGB16 output and noise stats:
  x86 GCC SSE2, x86 portable vector (-DM9_PORTABLE_SIMD), and with --arm64 the
  arm64 portable vector build with AMaZE compiled by clang (the phone's compiler)
  and the arm64 forced-scalar build, run under qemu.
Each 3.81 build must equal the same 3.80 build for every case (all CFAs, with and
without phase noise, every band tail, 12.5 MP, and 50 MP on x86), in three modes:
trial_reconstruct_perf, the JNI route that frees the noise planes after the blend,
and a route that poisons those planes after the blend.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
GCC = '13'
CASES = [(1024, 768, cfa, noise) for cfa in range(4) for noise in (0, 1)] + [
    (1030, 1030, 1, 1),   # last band 6 rows (< 16)
    (1100, 1281, 3, 1),   # last band 1 row
    (1024, 1296, 2, 1),   # last band exactly 16 rows
    (2048, 300, 0, 1),    # two bands, tail 44
    (64, 64, 0, 1),       # minimum frame
    (4096, 3072, 0, 1),   # 12.5 MP stream
    (8192, 6144, 1, 1),   # 50 MP stream
]
LARGE = 4096 * 3072


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def sources(tree):
    ct = tree / 'app/src/main/cpp/colourtrial1c'
    return ct, [ct / 'reconstruct.cpp', ct / 'phase_noise.cpp', ct / 'upstream/border.cc']


def build(tree, out, kind, work):
    ct, srcs = sources(tree)
    flags = ['-std=c++17', '-O3', '-pthread', '-fopenmp', '-ffp-contract=off', '-fno-fast-math', '-w',
             '-I' + str(ct / 'upstream/include')]
    harness = HERE / 'm9_window_harness.cpp'
    if kind == 'x86-sse2':
        run(['g++', *flags, str(harness), *map(str, srcs), str(ct / 'upstream/amaze.cc'), '-o', str(out)])
    elif kind == 'x86-portable':
        run(['g++', *flags, '-U__SSE2__', '-DM9_PORTABLE_SIMD', str(harness), *map(str, srcs),
             str(ct / 'upstream/amaze.cc'), '-o', str(out)])
    elif kind == 'arm64-forced-scalar':
        run(['aarch64-linux-gnu-g++', *flags, '-static', '-DM9_AMAZE_FORCE_SCALAR', str(harness), *map(str, srcs),
             str(ct / 'upstream/amaze.cc'), '-o', str(out)])
    else:  # arm64-clang: AMaZE by clang as on Android; the rest by the GCC cross toolchain (libgomp)
        inc = ['-isystem', f'/usr/aarch64-linux-gnu/include/c++/{GCC}', '-isystem',
               f'/usr/aarch64-linux-gnu/include/c++/{GCC}/aarch64-linux-gnu', '-isystem', '/usr/aarch64-linux-gnu/include']
        obj = work / (out.name + '-amaze.o')
        run(['clang++', '--target=aarch64-linux-gnu', '-std=c++17', '-O3', '-ffp-contract=off', '-fno-fast-math', '-w',
             *inc, '-I' + str(ct / 'upstream/include'), '-c', str(ct / 'upstream/amaze.cc'), '-o', str(obj)])
        run(['aarch64-linux-gnu-g++', *flags, '-static', str(harness), *map(str, srcs), str(obj), '-o', str(out)])


def execute(binary, arm, mode, case, out):
    w, h, cfa, noise = case
    cmd = (['qemu-aarch64'] if arm else []) + [str(binary), mode, str(out), str(w), str(h), str(cfa), str(noise), '4']
    stats = json.loads(run(cmd, capture_output=True, text=True).stdout)
    digest = hashlib.sha256()
    with out.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            digest.update(block)
    out.unlink()
    return digest.hexdigest(), stats


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    parent, cand, out = (Path(a).resolve() for a in args[:3])
    out.mkdir(parents=True, exist_ok=True)
    kinds = ['x86-sse2', 'x86-portable'] + (['arm64-clang', 'arm64-forced-scalar'] if '--arm64' in sys.argv else [])
    rows, ok = [], True
    for kind in kinds:
        arm = kind.startswith('arm64')
        pbin, cbin = out / f'm9-{kind}-380', out / f'm9-{kind}-381'
        build(parent, pbin, kind, out)
        build(cand, cbin, kind, out)
        for case in CASES:
            w, h, cfa, noise = case
            if (arm and w * h > LARGE) or (kind == 'x86-portable' and w * h > LARGE):
                continue
            base, bstats = execute(pbin, arm, 'perf', case, out / 'p.bin')
            perf, _ = execute(cbin, arm, 'perf', case, out / 'c.bin')
            jni, jstats = execute(cbin, arm, 'jni', case, out / 'j.bin')
            poisoned, _ = execute(cbin, arm, 'release', case, out / 'r.bin')
            same = base == perf == jni == poisoned
            ok &= same
            row = dict(build=kind, width=w, height=h, cfa=cfa, phaseNoise=bool(noise), outputSha256=base, identical=same,
                       parentConvertAmazeMs=round(bstats['convertMs'] + bstats['amazeMs'], 1),
                       candidateConvertAmazeMs=round(jstats['convertMs'] + jstats['amazeMs'], 1),
                       parentPeakKb=bstats['peakKb'], candidatePeakKb=jstats['peakKb'])
            rows.append(row)
            print(json.dumps(row), flush=True)
    (out / 'M9_WINDOW_PARITY_381.json').write_text(json.dumps({'cases': rows, 'allIdentical': ok}, indent=2) + '\n')
    if not ok:
        sys.exit('LARGERAW381 M9 reconstruction changed output')
    print('LARGERAW381 M9 reconstruction: every output bit identical')


if __name__ == '__main__':
    main()
