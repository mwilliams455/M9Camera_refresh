# M9Cam 4.90 · Faster M10-R photos, and the M9 colour step in warm light

Based on 4.89. Version code 27503. No new switches, no change to any look, exposure or white balance.
Every finished pixel and every recorded statistic is the same as in 4.89.

## What was slow

Rendering a 50 MP M10-R photo took 3.0 s in 4.87 (Xiaomi 15 Ultra main camera). These steps are changed:

| Step in the user's 4.87 photo | Time | 4.90 |
|---|---:|---|
| Demosaic (AMaZE) | 955 ms | reads the RAW picture in place; each tile is rounded while it is still in the cache |
| Noise step | 731 ms | works row by row through a few small buffers, not whole planes per band |
| Colour and tone | 648 ms | runs of 256 pixels |
| Writing the turned rows into the picture | 277 ms | native, on all cores; was Java on one core |
| RAW scaling (its native part) | 212 ms | one table per CFA colour, runs of 256 pixels, up to 8 workers instead of 4 |

Monochrom photos do not use this code. M9 photos do not either, but see `PAIRS490` below.

Measured on a 4-core computer with the user's own 50 MP frame:

| Step | 4.89 | 4.90 |
|---|---:|---:|
| Demosaic | 828 ms | 789 ms |
| Noise step, 8 threads | 822 ms | 403 ms |
| Colour and tone | 494 ms | 262 ms |
| Writing the turned rows | 187 ms | 81 ms |
| RAW scaling | 136 ms | 49 ms |

All but the noise step were built with the phone's compiler; the noise step was built with GCC. The noise step's
working memory for that frame fell from 324 MB to 15 MB.

The saving on the phone has not been measured. The JSON has `nativeRuns490`, with the number of bands the native
code wrote and the number that Java had to write.

## The M9 colour step in warm light (`PAIRS490`)

4.89 was meant to more than halve the M9 colour and tone step. In the user's first 4.89 photo, taken under a warm
lamp, it went from 1,063 to 1,006 ms.

4.89 renders 256 pixels at a time from a table. A pixel pair that the table cannot settle needs the original code,
and 4.89 sent the whole run there. It also marked every golden brown as unsettled whenever the yellow lift is on,
as it was in both of the user's M9 photos. In the lamp photo about 33% of the pairs are such browns, and about 88%
of the runs have at least one (both estimated from the JPEG).

Now only the pair goes to the original code, and a brown is marked only where the yellow lift can reach it.
Measured with samples made from the user's own JPEGs, 4 cores:

| Colours of | 4.88 | 4.89 | 4.90 |
|---|---:|---:|---:|
| the lamp photo | 689 ms | 765 ms | 205 ms |
| the daylight photo | 639 ms | 502 ms | 274 ms |

The pixels and statistics are the same in all three. `patches/m9colourruns489/host/exact489.cpp` covers it: every
(cb, cr) with every luma sum, with the yellow lift off, weak and full.

## Why the M10-R pixels are the same (`M10RRUNS490`)

- **Same arithmetic, side by side.** Same operations in the same order, without branches. The native libraries are
  still built without fused multiply-adds.
- **One shorter formula.** `v / 65535.0` is replaced by two multiplications and an addition. The check compares it
  with the division for all 65,536 values.
- **Anything unusual goes to the original loop.** A run of 256 pixels with a value that is not finite writes and
  counts nothing, and the original loop renders it. So do all settings other than the photo's normal ones.
- **The noise step's bands still overlap.** Each band needs a few rows of its neighbours as they were before the
  noise step. The first rows are copied before any worker can change them, and a band keeps its last rows back
  until the next band has its copy. The original kernel stays for bands shorter than that overlap.
- **The write has a way back.** If the native write is not possible, the Java code writes that band as before.

## Checks

`host/exact490.cpp` prints one digest per case. It is built against 4.89 and against the current source, and both
reports must be the same text: 4,140 cases covering all CFA orders, all rotations, odd and very small sizes, 1 to 8
workers, black and white levels at their limits, lens shading, colour settings that are not finite, all noise
options, and refused calls. Fresh memory is filled with different junk in the two runs.

    bash patches/m10rruns490/host/build.sh SOURCE_TREE OUT g++ -w && OUT > report.txt     # about 20 s
    OUT --quick noise                                                                     # one step, fewer cases

It also checks that the demosaic reads each RAW row once and no row it does not need: before every band, all other
rows are overwritten with junk. `patches/largeraw381/host/amaze_window_parity381.py` counted copied rows for this,
and now expects none.

GitHub runs the full comparison on the host and a smaller one as ARM64 code. It has also been run under the
address and undefined-behaviour checkers and under ThreadSanitizer.
