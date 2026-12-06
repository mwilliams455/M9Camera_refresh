# M9Cam 3.95 M9 colour render performance

Two changes reduce work in the M9 colour still renderer. Compare the same RAW, metadata, look settings and orientation between 3.94 and 3.95. The acceptance criterion is zero differing pixel components. Phone timing fields are `amazePhaseNoiseMs` and `chromaPrepareMs`.

## Phase noise

Sum the nine same-colour samples in their original row-major order, keeping the partial sum in a register. For patches containing censored samples, store zero for an excluded distance term and count only valid terms. Each target retains the original neighbour order, minimum valid count, weights, exponential and final rounding. Rows containing censored samples can now use the same accumulation loop as clean rows. The copied input preserves excluded centre pixels. The six-pixel border is copied as before.

## Chroma preparation

Transform the RAW-derived RGB into the existing Q14 band and preserve the two halo rows for the next band before writing output. Each worker then corrects its own output row directly. This removes a second RGB band and its copy, saving 3,244,032 bytes at a 4096-pixel width and 6,488,064 bytes at 8192.

The directional median uses integer min/max. A zero squared distance is the minimum possible and leaves the transformed pixel intact. When two directions have the same nonzero distance, the first direction still wins. Each colour residual is within ±32,766, so the sum of two squared residuals fits in a signed 32-bit integer. Gain, chroma strength, luminance coefficients, and rounding keep their original precision and evaluation order.

## Host measurements

Comparison against 3.94 on x86-64 using four workers, with five alternating measurements per version. Values are rounded medians in milliseconds. Phase noise used the mixed synthetic scene; chroma preparation used the gradient and noise fixture. Each measurement included a full buffer comparison after the timed call.

| Resolution | Phase noise, 3.94 → 3.95 | Chroma preparation, 3.94 → 3.95 |
|---|---:|---:|
| 4096 × 3072 | 751 → 530 | 567 → 333 |
| 8192 × 6144 | 2,822 → 1,964 | 3,073 → 1,315 |

Phase-noise time reductions across all four synthetic scene types ranged from 8–36% at 12.5 MP and 10–33% at 50 MP. These are host stage measurements. The phone's render sidecar records the two stage durations for a device comparison.

## Reproduce the comparisons

Reconstruct the sources with `python3 scripts/ci/prepare_395.py DEST`, choosing a fresh directory outside the checkout. On Linux with g++, OpenMP and NumPy, run:

```sh
python3 patches/renderperf395/phase_parity.py DEST/PhotonCamera_394 DEST/PhotonCamera_395 --benchmark
OMP_THREAD_LIMIT=4 python3 patches/renderperf395/chroma_parity.py DEST/PhotonCamera_394 DEST/PhotonCamera_395 REPORT_DIR --repeats 5
```

Both checks compare the complete stage buffers. The phase check varies worker counts, frame and tile edges, noise variance, and clipping. The chroma check exercises band edges, gradients, clipped colours, and colour-distance ties. For small inputs it also compares against the scalar implementation. Both include 4096 × 3072 and 8192 × 6144 frames in the commands above.

The repository's full-render check hashes the dimensions and all rendered ARGB pixels. See [the golden render instructions](../../scripts/ci/golden/README.md).
