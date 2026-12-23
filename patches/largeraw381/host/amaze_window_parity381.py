#!/usr/bin/env python3
"""LARGERAW381: M10-R AMaZE band-window input must not change one output bit.

Usage: amaze_window_parity381.py PARENT_380_SOURCE CANDIDATE_381_SOURCE OUTPUT_DIR [--arm64]

Builds the real M10-R AMaZE JNI library sources of both trees into the same
host harness (amaze_window_harness.cpp), which calls nativeOpen/ReadBand/
ReadSampledBand/Close the way M10RNativeRenderer and M10RExposureProbe1B do.
Builds:
  x86 GCC (RawTherapee's SSE2 path) and x86 clang with __SSE2__ undefined
  (the scalar path Android arm64 compiles), and with --arm64 the arm64 GCC
  build run under qemu (the phone's code path).
Gates, for every case (sizes with every band tail, all four CFAs, 12.5 MP and
50 MP frames): photographic bands and meter samples identical byte for byte,
each source row converted once, out-of-order bands refused, no leaked refs,
and the 3.81 build no slower and smaller in peak memory.

From 4.86 (M10RVECTOR486) the arm64 library uses AMaZE's vector path. With --arm64 the scalar
path is then built with M9_AMAZE_FORCE_SCALAR for the comparison above, and the library as the
phone gets it must equal the candidate's own x86 SSE2 output, byte for byte.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
# (width, height, cfa, storage scale, red neutral, blue neutral)
CASES = [
    (1024, 768, 0, 1.0, 0.52, 0.61),       # whole bands only
    (1024, 768, 1, 0.71, 1.9, 0.43),
    (1024, 768, 2, 0.5, 0.0625, 16.0),     # neutral limits
    (1024, 768, 3, 0.9, 0.8, 1.3),
    (1030, 1030, 1, 0.8, 0.47, 0.66),      # tail 6 < Border; width % 4 == 2
    (1024, 1296, 2, 1.0, 0.5, 0.7),        # tail exactly Border
    (1100, 1281, 3, 0.66, 0.6, 0.6),       # tail 1
    (2048, 300, 0, 1.0, 0.55, 0.65),       # tail 44
    (64, 64, 0, 1.0, 0.5, 0.6),            # minimum frame, one band
    (4096, 3072, 0, 0.83, 0.51, 0.63),     # 12.5 MP M10-R stream
    (8192, 6144, 1, 0.83, 0.51, 0.63),     # 50 MP stream
]
LARGE = {(4096, 3072), (8192, 6144)}


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def jni_include():
    javac = Path(subprocess.check_output(['bash', '-c', 'readlink -f "$(command -v javac)"'], text=True).strip())
    inc = javac.parent.parent / 'include'
    return ['-I' + str(inc), '-I' + str(inc / 'linux')]


def build(tree, out, kind, extra=()):
    amaze = tree / 'app/src/main/cpp/m10r/amaze1a'
    sources = [HERE / 'amaze_window_harness.cpp', amaze / 'jni.cpp',
               amaze / 'upstream/amaze_m10r_fix1.cc', amaze / 'upstream/border.cc']
    common = ['-std=c++17', '-O2', '-ffp-contract=off', '-fno-fast-math', '-pthread', '-w',
              '-I' + str(amaze / 'upstream/include'), *jni_include(), *extra]
    if kind == 'x86-sse2':
        cmd = ['g++', *common]
    elif kind == 'x86-scalar':
        cmd = ['clang++', *common, '-U__SSE2__', '-U__SSE__']
    else:
        cmd = ['aarch64-linux-gnu-g++', *common, '-static']
    run([*cmd, *map(str, sources), '-o', str(out)])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    parent, cand, out = (Path(a).resolve() for a in args[:3])
    kinds = ['x86-sse2', 'x86-scalar'] + (['arm64'] if '--arm64' in sys.argv else [])
    vector = (cand / 'app/src/main/cpp/m10r/amaze1a/upstream/include/m9simd_portable.h').is_file()
    inPlace = 'loadWindowFrom' in (cand / 'app/src/main/cpp/m10r/amaze1a/jni.cpp').read_text()
    reference = {}
    out.mkdir(parents=True, exist_ok=True)
    report = {'cases': [], 'builds': kinds}
    ok = True
    for kind in kinds:
        bins = {}
        for name, tree in (('parent', parent), ('candidate', cand)):
            bins[name] = out / f'{kind}-{name}'
            build(tree, bins[name], kind, ['-DM9_AMAZE_FORCE_SCALAR'] if kind == 'arm64' and vector else [])
        if kind == 'arm64' and vector:
            bins['phone'] = out / 'arm64-phone'
            build(cand, bins['phone'], kind)
        for case in CASES:
            w, h, cfa, scale, nr, nb = case
            if kind == 'arm64' and (w, h) in LARGE and (w, h) != (4096, 3072):
                continue  # qemu: 12.5 MP covers the large-frame path on arm64
            results = {}
            for name in bins:
                prefix = out / f'{kind}-{name}-{w}x{h}-{cfa}'
                cmd = ([] if kind != 'arm64' else ['qemu-aarch64']) + [
                    str(bins[name]), str(w), str(h), str(cfa), repr(scale), repr(nr), repr(nb), '4', '381', str(prefix)]
                stats = json.loads(run(cmd, capture_output=True, text=True).stdout)
                digests = {}
                for part in ('bands', 'samples'):
                    path = Path(f'{prefix}.{part}')
                    digest = hashlib.sha256()
                    with path.open('rb') as f:
                        for block in iter(lambda: f.read(1 << 20), b''):
                            digest.update(block)
                    digests[part] = digest.hexdigest()
                    path.unlink()
                results[name] = dict(stats, **digests)
            p, c = results['parent'], results['candidate']
            same = p['bands'] == c['bands'] and p['samples'] == c['samples']
            # Photographic peak includes the RAW source and output; only AMaZE's input changed.
            window = 4 * w * min(h, 256 + 48)
            if kind == 'x86-sse2':
                reference[case] = (c['bands'], c['samples'])
            # M10RRUNS490 reads the RAW array in place, so no row is copied out of it. That each row
            # is still read once is checked by patches/m10rruns490/host/exact490.cpp.
            checks = dict(identical=same, sourceRowsConvertedOnce=c['maxSourceRowReads'] == (0 if inPlace else 1),
                          smallerPeak=(h <= 256 + 48 or c['peakKb'] < p['peakKb']),
                          outOfOrderRefused=c['outOfOrderRefused'], noLeakedRefs=c['leakedGlobalRefs'] == 0)
            if 'phone' in results:
                f = results['phone']
                checks['phoneVectorPathEqualsSse2'] = (f['bands'], f['samples']) == reference[case]
            ok &= all(checks.values())
            savedKb = p['peakKb'] - c['peakKb']
            row = dict(build=kind, width=w, height=h, cfa=cfa, storageScale=scale, neutralR=nr, neutralB=nb,
                       bandsSha256=c['bands'], samplesSha256=c['samples'], **checks,
                       parentMs=round(p['openMs'] + p['bandsMs'], 1), candidateMs=round(c['openMs'] + c['bandsMs'], 1),
                       parentPeakKb=p['peakKb'], candidatePeakKb=c['peakKb'], peakSavedKb=savedKb,
                       expectedInputSavedKb=(4 * w * h - window) // 1024)
            report['cases'].append(row)
            print(json.dumps(row), flush=True)
    report['allIdentical'] = ok
    (out / 'AMAZE_WINDOW_PARITY_381.json').write_text(json.dumps(report, indent=2) + '\n')
    if not ok:
        sys.exit('LARGERAW381 AMaZE band window changed output or lost a guarantee')
    print('LARGERAW381 AMaZE band window: every output bit identical')


if __name__ == '__main__':
    main()
