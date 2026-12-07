#!/usr/bin/env python3
"""Compare 3.94 and candidate native pre-SAT Q14 pixels, including band edges."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import statistics
import time

import numpy as np


def native_tools(repo):
    path = repo / "patches/jpegperf346/host/native_parity346.py"
    spec = importlib.util.spec_from_file_location("m9_native_parity346", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_image(width, height, seed, pattern):
    rng = np.random.default_rng(seed)
    image = rng.integers(0, 65536, (height, width, 3), dtype=np.uint16)
    if pattern == "gradient":
        # Gradients, noise, dark regions and clipped regions in each channel.
        x = np.linspace(0, 65535, width, dtype=np.int32)
        for y in range(height):
            base = (x + y * 65535 // max(1, height - 1)) // 2
            for ch, tint in enumerate((4000, -1000, 1500)):
                jitter = (image[y, :, ch].astype(np.int32) - 32768) // 32
                image[y, :, ch] = np.clip(base + tint + jitter, 0, 65535)
    if pattern == "corners":
        # Neighbours at the limits of Q14 trigger extrema, ties and equal medians.
        image[:] = np.where(image >= 32768, 65535, 0)
    return image


def compare_case(baseline, candidate, contexts, size, band, gain, pattern, repeats):
    width, height = size
    image = make_image(width, height, 3140 + width, pattern)
    scalar = None
    if image.size < 2_000_000:
        scalar = np.empty_like(image)
        status = baseline.trial_prepare(contexts[0], image.ctypes.data, width, height,
                                        gain, scalar.ctypes.data, band)
        assert status == 0
    elapsed = [[], []]
    digest = None
    for rep in range(repeats):
        first = None
        for index in ((0, 1) if rep % 2 == 0 else (1, 0)):
            result = image.copy()
            start = time.perf_counter_ns()
            rc = (baseline, candidate)[index].trial_prepare_inplace(
                contexts[index], result.ctypes.data, width, height, gain, band)
            elapsed[index].append((time.perf_counter_ns() - start) / 1e6)
            assert rc == 0, (size, band, gain, rc)
            if first is None:
                first = result
            elif not np.array_equal(first, result):
                raise AssertionError(f"{size} {pattern} band {band}: baseline/candidate mismatch")
            if scalar is not None and not np.array_equal(scalar, result):
                raise AssertionError(f"{size} {pattern} band {band}: frozen scalar mismatch")
        if rep == 0:
            digest = hashlib.sha256(memoryview(result).cast("B")).hexdigest()
        del first, result
    return {"size": size, "bandRows": band, "gain": gain, "input": pattern,
            "samplesCompared": int(image.size), "pixelsExact": True, "sha256": digest,
            "baselineMs": elapsed[0], "candidateMs": elapsed[1],
            "baselineMedianMs": statistics.median(elapsed[0]),
            "candidateMedianMs": statistics.median(elapsed[1])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    assert args.repeats > 0
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=True)
    native = native_tools(args.repo.resolve())
    native.bitmap_stub(root)
    libs = []
    for src, name in ((args.baseline, "baseline"), (args.candidate, "candidate")):
        lib = native.build_colour(src.resolve(), root, name)
        libs.append(lib)
    curve = np.fromfile(args.baseline / "app/src/main/assets/m9/m9_curve02_firmware.bin", dtype=np.uint8)
    camera = np.array([[1.1, -.06, -.04], [-.07, 1.11, -.04], [-.03, -.07, 1.1]])
    ctx = np.r_[np.ones(3), camera.ravel(), np.tile(np.eye(3).ravel(), 4)]
    contexts = [lib.trial_context(ctx.ctypes.data, curve.ctypes.data) for lib in libs]
    rows = []
    try:
        for size in [(1, 1), (1, 9), (2, 1), (3, 3), (31, 37), (129, 385), (130, 257)]:
            for band in (2, 31, 128):
                for pattern, gain in (("corners", 8.), ("gradient", .3), ("random", 2**.25)):
                    rows.append(compare_case(*libs, contexts, size, band, gain, pattern, 1))
        for size in [(4096, 3072), (8192, 6144)]:
            row = compare_case(*libs, contexts, size, 128, 2**.25, "gradient", args.repeats)
            rows.append(row)
            print(json.dumps(row), flush=True)
    finally:
        for lib, context in zip(libs, contexts):
            lib.trial_destroy(context)
    (root / "chroma.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
