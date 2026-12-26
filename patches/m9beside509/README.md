# M9Cam 5.09 · M9's second noise step beside the demosaic, and a lighter GPU program

Based on 5.08. Version code 27522. No new switch, no change to any look, exposure or white balance. Every finished pixel is
the same as in 5.08. Only M9 photos with **RAW noise filter on the GPU (test)** set to GPU take the new route. The setting that
checks the GPU against the processor runs the new GPU program too, but still uses the processor's result. M10-R and
Monochrom are not touched.

## Why

In the test phone's (Xiaomi 15 Ultra) M9 photos at 50 MP the noise filter and the demosaic, which run at the same time since
4.92, took about 1.25 s of a 2.1 to 2.6 s render, and the second noise step after them 0.3 s. During that 1.25 s the
processor's threads were busy only about five eighths of the time:

- One thread fed the GPU 24 strips one after the other. For each it handed over three textures, waited for the strip before,
  and then waited for the last processor step on that one. So the GPU stood still while the processor worked, and the
  other way round.
- The GPU program stopped all of its 256 pixels 49 times for every tile.

## What it does

**Steps side by side (`M9BESIDE509`, `NOISEBESIDE509`).**

- The feeding thread no longer waits for the last step on a strip before it sends the next. The noise levels of a strip
  are worked out while the GPU has the one before.
- The two steps that come after the demosaic now follow it down the photo, done by the same threads: the outer 16 pixels in
  each window, then the second noise step in bands of rows, as soon as the rows a band reads are finished. A band reads one
  row beyond each of its ends; copies of those rows are kept before a neighbour can change them.
- `M9NoiseCancel1B` still decides and records everything. If the step is done it takes the numbers over and does not run
  the step again.

**A lighter GPU program (`LIGHTGPU509`).**

- Four of the 24 comparisons go through at once: 14 stops for each tile instead of 49.
- A tile without a clipped sample, which is nearly all of them, skips the counting.
- Its input comes from buffers the processor writes straight into, instead of three textures.
- The sums and their order are what they were, so the error band that sends doubtful pixels back to the processor is too.

If the GPU or the memory fails at any point, the photo starts again on the old route, as before.

## Exactness

- `host/beside509.cpp` calls the app's own native functions both ways and compares every sample and count: 80 photos in
  odd and full widths, with a stand-in for the GPU that answers late, breaks off or returns nonsense, and with memory
  running out at each allocation. It also runs under the address, undefined-behaviour and thread sanitizers, on ARM64, and
  with the real GPU program on Mesa's software GPU.
- `M9GoldenGpuTest` (new) renders the 14 pinned golden photos that have a noise profile through the app's Java code with
  the filter set to GPU, 12.5 and 50 MP included. All 14 are pixel for pixel the pinned photos. Before 5.09 no test drew a
  whole photo on that route.
- 28 faults planted in the new code are each noticed: 22 by `beside509`, 3 by the check of 4.97, which has its own reference,
  2 by `M9GoldenGpuTest` and 1 by the new unit test.

## Measured

| | 5.08 | 5.09 |
|---|---:|---:|
| Noise filter to second noise step, a 50 MP frame of the test phone on a 4-core computer, imitated GPU slower than the processor | about 2,230 ms | about 1,770 ms |
| The same, processor slower than the GPU | no difference | |
| GPU program for one pixel, by Mesa's compiler for the phone's Adreno 830 | 7,550 instructions | 1,640 (2,560 with a clipped sample in the tile) |

**The saving on the phone has not been measured.** Phone and computer differ in which of the two waits for the other.

In the JSON, `colourTrial1C.overlap492.steps509` has the new steps' processor time, and `noiseCancel1B.besideDemosaic509` says
whether the second noise step ran beside the demosaic. Its `elapsedMs` is then its share of the threads' time, not a
separate wait. `gpuNoise476.finaliseOnProcessorMs` is now only the time spent waiting for the processor's last step.
