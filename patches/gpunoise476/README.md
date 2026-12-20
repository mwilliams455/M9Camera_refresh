# 4.76 GPU RAW noise filter (test)

## What it is for

At 50 MP the M9 colour render spends about 1.3–2.2 s in the RAW noise filter, the largest part
of the demosaic (December 50 MP sidecars, `amazePhaseNoiseMs`). 4.76 can run that filter on the
phone's GPU instead of the processor, behind a test setting, so the phone can show whether it
is faster and whether every pixel still matches.

## What changes in the photo

Nothing. Every choice of the setting gives the same photo as 4.75, pixel for pixel:

- The filter's output is `round(weighted mean)` of same-Bayer-phase neighbours
  (`colourtrial1c/phase_noise.cpp`). The GPU computes the mean's offset from the centre sample
  in single precision, plus a bound on its own rounding error from the arithmetic it did.
- The processor adds that offset to the centre sample. A value whose distance to a rounding
  boundary (x.5) is less than the bound + 2e-4 could round differently from the exact filter;
  those pixels are recomputed exactly, with the same code and order as `phase_noise()`. Every
  other pixel rounds the same way whichever precision computed it.
- The bound is (K1·A1 + K2·A2)/W + K3·|delta| (A1 = Σ w|d|, A2 = Σ w|x||d|, W = 1 + Σ w). The
  first-order worst case, with every GPU operation at the error OpenGL ES allows (division
  2.5 ULP, exp 3 + 2|x| ULP, + − × correctly rounded) and all errors adding up, is 4.3e-6,
  1.44e-6 and 1.75e-5. K1–K3 are twice that.
- Censored samples, the 6-pixel border, the count ≥ 7 rule and variance > 0 depend only on the
  censored flags and the stored float variance, which both paths read unchanged, so they give
  the same answers.
- Every photo also recomputes a sparse grid (1 in 37 columns × 1 in 41 rows) exactly. If any
  sampled GPU value is off by more than half its band, or the GPU returns a non-finite value,
  the GPU result is discarded and the processor filter runs.

## The setting

M9 menu → Advanced → Diagnostics → **RAW noise filter on the GPU (test)**:

| Choice | What runs | Photo from |
|---|---|---|
| Processor (as before) | processor filter | processor |
| GPU, checked against processor (default) | GPU, then processor; every pixel compared | processor |
| GPU | GPU; processor only if the GPU path fails | GPU |

Monochrom, M10-R and the live view are not affected.

## How it runs

`colourtrial1c/phase_noise_gpu.cpp`: an EGL pbuffer context (OpenGL ES 3.1) kept between photos,
one compute shader. The frame goes through in strips of about 2 million pixels (256 rows at
50 MP, 512 at 12.5 MP), double buffered: while the GPU filters one strip, the processor
finishes the previous one (rounding and exact rechecks). Strip memory on the GPU is about
60 MB and is freed after each photo. The calling thread's own EGL context is restored. The
display is never terminated (the app's own GL work shares it). If the GPU is busy with another
photo, or set-up failed once, the processor filter runs.

The JNI layer passes the filter into the demosaic as an optional callback
(`trial_reconstruct_perf_release476`), so `reconstruct.cpp` still builds alone for the older
parity checks.

## Sidecar

`colourTrial1C.gpuNoise476`: engine requested and used, status (or why the GPU did not run),
the GPU's name and OpenGL ES version, time for set-up, upload and dispatch, waiting for the GPU,
finishing on the processor, the whole GPU path, the processor filter, strips, pixels filtered,
pixels recomputed exactly (count and percent), sampled pixels and their largest error, and in
checked mode how many pixels differed (must be 0).

## Limits

- Not yet run on a phone. Whether it is faster is unknown: the GPU's speed on this shader, the
  share of pixels recomputed exactly (0.7 % on quiet synthetic scenes, up to 14 % on very noisy
  ones) and sharing the GPU with the live view all count.
- Checked mode runs both filters, so it is slower than either.
- The guarantee assumes the GPU meets the OpenGL ES precision rules; the sampled check and the
  checked mode are how the phone shows whether it does.

## Checks

- `scripts/ci/golden/gpu476/selftest.cpp` (CI, golden-render job): the real shader on Mesa's
  software GPU (llvmpipe, OpenGL ES 3.2), and the shader's arithmetic imitated in single
  precision both as written and with every division and exp() at the worst error allowed,
  against `phase_noise_symtile_adaptive_exact` on synthetic scenes (four noise levels, every
  Bayer offset, censored blobs, 1154 × 866, 2010 × 1500 (a short last strip), 12.5 MP and an
  8192-wide strip). Every pixel matches; the largest sampled error was 0.09 of its band
  (worst-case imitation), 0.02 on llvmpipe.
- Golden render: unchanged (the host build has no EGL, so it uses the processor filter).
  Locally the golden render was also run with the GPU path forced on llvmpipe: the 14 cases
  that use the noise filter (up to the 50 MP case, 24 strips of 256 rows) all ran on the GPU
  with status ok, 0.1–2.4 % of pixels recomputed exactly, largest sampled error 0.017 of its
  band, and all 30 pinned renders matched. (llvmpipe runs on the processor, so its timings say
  nothing about a phone GPU.)
- `M9GpuNoise476Test` (7): setting values, defaults, sidecar report.
