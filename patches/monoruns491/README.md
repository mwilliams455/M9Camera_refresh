# M9Cam 4.91 · Faster Monochrom photos

Based on 4.90. Version code 27504. No new switches, no change to any look or exposure.
Every finished pixel, every DNG sample and every recorded statistic is the same as in 4.90.
M9 and M10-R photos do not use this code.

## What was slow

Up to 4.90 a Monochrom photo went over the whole 50 MP frame six times, and two of those steps ran on one core.
Measured on a 4-core computer with the user's own 50 MP frame, photo held upright, DNG on:

| Step | 4.90 | 4.91 |
|---|---:|---:|
| RAW scaling | 90 ms | |
| Lens shading (Java, one core) | 266 to 460 ms | |
| Demosaic | 504 ms | |
| Grey copy for the DNG (Java, one core) | 825 ms | |
| Rescale after sharpening (one core) | 287 ms | |
| Grey, sharpening, tone, writing the picture | 885 ms | |
| **All of it** | **about 2,900 ms** | **about 330 ms** |

Held sideways: about 2,200 ms, now about 250 ms. **The saving on the phone has not been measured.**

## One pass (`MONORUNS491`)

`monoruns491.inc` goes from the RAW to the finished picture and the DNG samples in one pass, on up to 8 cores:

- Each worker takes 96 rows at a time and keeps only a few rows of each step.
- The arithmetic works on runs of 256 pixels, with simple loops the compiler can turn into vector code.
- Finished rows are turned and written 48 at a time, because the picture's rows are far apart in memory.

Memory at 50 MP: the 300 MB RGB plane and the 100 MB scaled RAW are no longer needed.

The old steps are still there. They render the photo when:

- hot pixels have to be repaired (long exposures for which the phone did not repair them),
- the lens-shading correction is off, or a comparison or one of the research modes 54 and 55 is on,
- the native pass declines (for example when it cannot get memory).

## The JPEG no longer waits for the DNG

The linear DNG (100 MB at 50 MP) was written, hashed and synced to storage before the JPEG went to the gallery. Now
the JPEG goes first. Two smaller changes: the DNG's samples are copied in blocks instead of one by one, and the
placement probe runs beside the render on its own thread.

## The Monochrom library ships from source

Up to 4.90 the installer carried the accepted 3.13 binary of `libmonocolor.so`. Its source changes for the first time
here, so from 4.91 the installer carries the one just built, under the same proof as the three libraries of 3.43:
the unchanged parent source must first rebuild the accepted binary exactly (`patches/exactperf1a/native_provenance.py`).

## Checks

- **`host/exact491.cpp`** renders random photos with the old steps and with the one pass, and compares every pixel,
  DNG sample and count. It varies size, colour filter layout, rotation, shading map, ISO, sharpening, toning, DNG on
  or off and the number of workers. CI also runs it with the address, undefined-behaviour and thread sanitizers and
  on ARM64.
- `host/steps490.h` holds the old route, including C++ ports of its Java and OpenCV steps. A private comparison of
  seven photos rendered by the whole 4.90 and 4.91 renderers (every step in Java, real OpenCV) found the same picture,
  the same DNG file and the same record, apart from times and the new fields.
- The golden render pins the pictures, and fails if a Monochrom photo there was not rendered in one pass.
- `MonoRuns491Test` covers the Java pieces: the DNG bytes, and when hot-pixel repair is not needed.

## In the JSON

`IMG_…_MONO_PRIMARY.json` (diagnostic files on) has `onePassRender491`, `onePassRenderElapsedMs`,
`onePassRenderWorkers` and `monoDngStageElapsedMs`. The separate steps then report no time of their own.
