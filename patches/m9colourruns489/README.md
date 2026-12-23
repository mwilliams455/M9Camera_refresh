# M9Cam 4.89 · Faster M9 photos

Based on 4.88. Version code 27502. No new switches, no change to any look, exposure or white balance.
Every finished pixel and every recorded statistic is the same as in 4.88.

## What was slow

A 50 MP M9 photo took 7.4 s of processing in 4.87 (Xiaomi 15 Ultra main camera). 4.88 dealt with the noise
step (1.7 s). Most of the rest went pixel by pixel through code the compiler cannot vectorise, or through work
on one core.

| Step in the user's 4.87 photo | Time | 4.89 |
|---|---:|---|
| Colour preparation (camera to M9 colour, then the chroma step) | 805 ms | runs of 256 pixels |
| Colour and tone (matrix, curve, tint guard, browns, oranges, write) | 1,063 ms | runs, with one table per photo for the chroma part |
| Finishing the GPU noise pass on the processor | 327 ms | runs; only pixels near a rounding boundary go one by one |
| Noise estimate per pixel | 176 ms | runs |
| Demosaic result to 16 bits | 201 ms | runs |
| Border of the demosaic | 95 ms | shared between the cores |
| Clearing working memory that is overwritten anyway | about 240 ms | gone |
| RAW scaling and its copy | 217 ms | one table per photo, 8 workers, written straight into the Java array |

M10-R and Monochrom photos do not use this code.

Measured on a computer with the user's own 50 MP M9 photo or a frame of the same size:

| Step | 4.88 | 4.89 |
|---|---:|---:|
| Colour preparation, 4 cores | 961 ms | 400 ms |
| Colour and tone, 4 cores | 574 ms | 212 ms |
| RAW scaling, 4 cores | 83 ms | 26 ms |
| Noise estimate, 1 core, 1,024 rows, the phone's compiler | 88 ms | 26 ms |
| GPU noise finish, 1 core, 1,024 rows, the phone's compiler | 151 ms | 104 ms |

The saving on the phone has not been measured. The JSON names the code as `nativeColourRuns: COLOURRUNS489`.

## Why the pixels are the same (`COLOURRUNS489`)

Two methods, both in `app/src/main/cpp/m9colourruns489.inc`:

- **Same arithmetic, side by side.** Same operations in the same order, on 256 pixels at a time, without
  branches. The native library is still built without fused multiply-adds.
- **Cheaper arithmetic with a proof.** Where a shorter formula is used, the largest possible difference from the
  original is known. A sample can only come out differently when it lies that close to a rounding boundary. Those
  samples, a few per million, are computed with the original code.
  - Colour preparation skips the trip through hue and saturation, because the photo's hue table changes nothing.
  - The chroma step's blend is done in whole numbers (40,000ths). Exact ties go to the original.
  - After the tone curve, a pixel pair shares one whole-number colour difference, so tint guard, golden browns
    and oranges fit in one table. Entries near a tie, and all that the yellow test might touch, are marked for
    the original.

The scalar kernels stay in the source. They render everything outside the photo's normal settings (probe modes,
sky modes 1 to 8, a hue table that does something, no memory for the table) and serve as the reference.

## Checks

`host/exact489.cpp` compares every changed step with the original, byte for byte: all four CFA orders, all six
rotations, odd widths, frames down to one pixel wide, all look combinations, every (cb, cr) with every luma sum,
frames built to land on rounding ties, and GPU results that are not a number, infinite or out of range.

    bash patches/m9colourruns489/host/build.sh SOURCE_TREE OUT g++ -w && OUT          # about 15 s
    OUT --quick demosaic                                                             # one step, small frames

GitHub runs it on the host and as ARM64 code. It has also been run with the phone's compiler, under the address and
undefined-behaviour checkers, with junk in all fresh memory, and under ThreadSanitizer (with an OpenMP runtime
that checker can follow; a barrier removed on purpose was reported).

The demosaic comparison leaves out the outer 16 pixels, because AMaZE leaves a few of those samples unsettled in
every version. The border step replaces them, and the comparison after it covers the whole frame.
