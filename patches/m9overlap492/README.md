# M9Cam 4.92 · Faster M9 photos, part three

Based on 4.91. Version code 27505. No new switches, no change to any look, exposure or white balance.
Every finished pixel and every recorded statistic is the same as in 4.91, apart from the repeatability fix below.

## What was slow

The user's 4.89 photo (50 MP, Xiaomi 15 Ultra main camera) spent 5.3 s in processing. 4.90 dealt with colour and tone.
Of what was left, this version changes:

| Step in that photo | Time | 4.92 |
|---|---:|---|
| Noise estimate, GPU noise filter, demosaic: one after the other | 1,929 ms | at the same time |
| Meter: reducing the picture (OpenCV, one core) | 395 ms | native, all cores |
| Meter: median and highlight level (one core) | 104 ms | native, fewer passes |
| Lens shading (Java) | 139 ms | native |
| Back from the shading scale (OpenCV, one core) | about 65 ms | native, all cores |

Measured on a 4-core computer at 50 MP, with a stand-in for the GPU that takes as long as the phone's (900 ms with its
last step). The computer's demosaic and noise estimate happen to take as long as the phone's:

| Step | 4.91 | 4.92 |
|---|---:|---:|
| Noise estimate, noise filter and demosaic | 1,790 to 1,900 ms | 1,020 to 1,090 ms |

**The saving on the phone has not been measured.** From these figures it should be a little over one second per photo.

## Demosaicing while the GPU filters (`M9OVERLAP492`)

The GPU filtered the whole RAW before the first demosaic tile began, with the processor mostly waiting. Now the
photo's own thread feeds the GPU strip by strip, and up to 8 plain threads share the rest:

- They first do the rows the GPU needs (the noise estimate of the next strip, the last step on the strip it returned).
- Otherwise they demosaic the next window of 512 x 128 pixels whose filtered rows are back.
- A window's input, colour planes and rounding stay in the core's own cache.

AMaZE's own 160-pixel tiles stay where they were, because every window starts on a multiple of their 128-pixel step.
Noise planes are kept for two strips instead of the whole photo, about 230 MB less at 50 MP.

This needs the setting **RAW noise filter on the GPU (test)** at **GPU**, as on the user's phone. The app's default checks
the GPU against the processor's filter on every photo, which has to be done one after the other.

If the GPU fails, or a thread cannot get memory, the photo goes through the old route with the processor's filter.
The JSON says so in `colourTrial1C.overlap492`.

## The native steps (`M9STEPS492`)

`m9steps492.inc` has lens shading, the scale restore, the meter's reduction and its statistics. Two of them stand in for
OpenCV, whose rounding depends on how it was built. The phone's build uses fused multiply-adds in some places, and so
does the native code on ARM. The app also checks for itself: it compares the scale over all 65,536 values for each
photo, and the reduction on a test picture once per start. If either differs, OpenCV does the step as before.
The JSON says which route each step took in `nativeSteps492`.

## OpenMP rests sooner (`OMPIDLE492`)

After each parallel step, OpenMP's threads kept spinning for 200 ms in case more work came, on the cores the next step's
own threads need. `KMP_BLOCKTIME=1` makes them rest after 1 ms. It applies to all three modes.

## AMaZE now repeats itself

Near fine detail at the edge of a tile, AMaZE reads a few colour differences it has not filled in. It found there
whatever the thread's previous tile had left, so a few pixels could come out slightly different from one run to the
next, in every version up to 4.91. Those places now start at zero, as they do in a thread's first tile. Tiles that the
photo's edge cuts short, at sizes that do not divide by 128, start from zeros altogether.

This was found by filling the leftovers with junk: before the fix it reached the photo, and now it does not. Synthetic
photos with fine detail, demosaiced with 1 and with 4 threads:

| Size | Photos that differed in 4.91 | In 4.92 |
|---|---:|---:|
| 1024 x 768 | 4 of 250 | 0 of 250 |
| 634 x 392 | 270 of 2,100 | 0 of 1,400 |

## Checks

- **`host/overlap492.cpp`** compares whole photos with the old route: random sizes, colour filter layouts, strip heights
  and thread counts, a GPU that answers late, and one that fails or returns a value that is not a number. GitHub runs it
  on the host, with the address, undefined-behaviour and thread sanitizers, as ARM64 code, and with the real compute
  shader on Mesa's software GPU. Four mistakes planted on purpose were all reported.
- **`host/steps492.cpp`** compares the shading loop and the meter statistics with the code they replace.
- The reduction was compared with OpenCV 4.13.0 on a computer, and with the phone's own ARM64 routine in an emulator.
- The golden render requires the native steps and pins every pixel.
- Six photos (the user's own frame at 12 and 50 MP, and synthetic ones; upright and turned, zoomed, with and without a
  noise profile) went through the whole 4.91 and 4.92 renderers with the GPU filter on Mesa's software GPU. Every pixel
  and every recorded value was the same, apart from times and the fields that name the routes.
