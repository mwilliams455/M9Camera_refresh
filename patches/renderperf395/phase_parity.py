#!/usr/bin/env python3
"""Compare the production phase-noise kernel in two prepared M9Cam source trees.

Requires GCC, libgomp and NumPy. --benchmark adds full-frame, alternating
measurements. Every case compares the complete uint16 output, including borders.
"""
import argparse
import ctypes
import json
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time

import numpy as np


def build(source, library):
    path = Path(source) / 'app/src/main/cpp/colourtrial1c/phase_noise.cpp'
    subprocess.run([os.environ.get('CXX', 'g++'), '-std=c++17', '-O3',
                    '-fno-fast-math', '-ffp-contract=off', '-fopenmp', '-shared',
                    '-fPIC', str(path), '-o', str(library)], check=True)
    function = ctypes.CDLL(str(library)).phase_noise_symtile_adaptive_exact
    pointer = ctypes.c_void_p
    integer = ctypes.c_int
    function.argtypes = [pointer, pointer, pointer, integer, integer, pointer, integer]
    function.restype = integer
    return function


def fixture(w, h, kind):
    rng = np.random.default_rng(395)
    raw = rng.integers(11800, 12200, (h, w), dtype=np.uint16)
    variance = np.full((h, w), 22500, dtype=np.float32)
    censored = np.zeros((h, w), dtype=np.uint8)
    if kind == 'flat':
        raw.fill(23000)
    elif kind == 'detail':
        raw = rng.integers(0, 65536, (h, w), dtype=np.uint16)
        variance[:] = raw
        variance += 10
    elif kind == 'mixed':
        # Tile boundaries, texture, a censored block, individual invalid samples.
        x = np.arange(w, dtype=np.int32)
        for y in range(h):
            shade = ((x // 35 + y // 43) % 19) * 1750
            raw[y] = raw[y] + shade
        variance[:] = raw
        variance *= 0.9
        variance += 1500.
        censored[h//4:h//2, w//4:w//2] = 1
        censored[::211, ::223] = 1
        variance[::97, ::127] = 0
    elif kind == 'dense':
        censored[::7, ::5] = 1
        variance[::11, ::13] = 0.
    return raw, variance, censored


def invoke(kernel, planes, output, workers):
    raw, variance, censored = planes
    h, w = raw.shape
    start = time.perf_counter_ns()
    status = kernel(raw.ctypes.data, variance.ctypes.data, censored.ctypes.data,
                    w, h, output.ctypes.data, workers)
    if status != 0:
        raise RuntimeError(f'phase kernel returned {status}')
    return (time.perf_counter_ns() - start) / 1e6


def compare(kernels, planes, workers, repeats):
    output = [np.empty_like(planes[0]) for _ in kernels]
    elapsed = [[], []]
    # First pair warms the workers and pages. All pairs must match byte-for-byte.
    for iteration in range(repeats + 1):
        for idx in ((0, 1) if iteration % 2 == 0 else (1, 0)):
            duration = invoke(kernels[idx], planes, output[idx], workers)
            if iteration:
                elapsed[idx].append(duration)
        if not np.array_equal(*output):
            mismatches = np.count_nonzero(output[0] != output[1])
            raise RuntimeError(f'{mismatches} differing uint16 samples')
    return elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--benchmark', action='store_true')
    parser.add_argument('--workers', type=int, default=4, choices=range(1, 9))
    parser.add_argument('--repeats', type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('--repeats must be positive')
    with tempfile.TemporaryDirectory() as tmp:
        kernels = [build(tree, Path(tmp) / f'{name}.so') for tree, name in
                   ((args.baseline, 'baseline'), (args.candidate, 'candidate'))]
        cases = samples = 0
        for w, h in [(16, 16), (31, 37), (65, 67), (129, 131),
                     (513, 257), (1031, 515)]:
            for kind in ['flat', 'detail', 'smooth', 'mixed', 'dense']:
                planes = fixture(w, h, kind)
                for workers in [1, 2, 4, 8]:
                    compare(kernels, planes, workers, 0)
                    cases += 1
                    samples += w * h
        print(json.dumps({'exactCases': cases, 'samplesCompared': samples}), flush=True)
        if args.benchmark:
            for w, h in [(4096, 3072), (8192, 6144)]:
                for kind in ['smooth', 'detail', 'mixed', 'dense']:
                    times = compare(kernels, fixture(w, h, kind), args.workers, args.repeats)
                    before, after = map(statistics.median, times)
                    print(json.dumps({'size': [w, h], 'scene': kind,
                                      'baselineMs': times[0], 'candidateMs': times[1],
                                      'medianReductionPercent': 100*(before-after)/before,
                                      'exact': True}), flush=True)


if __name__ == '__main__':
    main()
