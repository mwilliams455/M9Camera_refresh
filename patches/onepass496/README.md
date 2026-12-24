# M9Cam 4.96 · M10-R photos in one pass

Based on 4.95. Version code 27509. No new switches, no change to any look, exposure or white balance. Every finished
pixel and every recorded statistic is the same as in 4.95. M9 and Monochrom photos do not use this code.

## Where the time went

A 50 MP M10-R render on the test phone (Xiaomi 15 Ultra, main camera), from the user's own JSON files:

| Step | 4.92 | 4.94, phone slower that day |
|---|---:|---:|
| Demosaic (AMaZE), 24 bands | 578 ms | 1,013 ms |
| Noise step | 240 ms | 425 ms |
| Colour and tone, 24 bands | 227 ms | 451 ms |
| RAW scaling and statistics | 106 ms | 254 ms |
| Turned write, 24 bands | 94 ms | 154 ms |
| Diagnostic white-balance probe | 20 ms | 112 ms |
| EA border | 23 ms | 63 ms |
| Whole render | 1,388 ms | 2,662 ms |

Per pixel and core, the phone needs about 1.1 times as long as the development computer for the noise step, which is
one long pass, but 1.5 to 1.9 times as long for the three steps that work band by band. Each of those starts its
threads and waits for the slowest one 24 times a photo, and hands 6 to 24 MB to the next step.

## One pass over the tiles (`M10RONEPASS496`)

`amaze1a/develop496.h`: each worker takes a 128 x 128 tile from the scaled RAW to the turned picture, and the workers
run without a stop from the first tile to the last. The band loop stays in `M10RNativeRenderer`. It draws every other
setting (Low and High saturation, a tone table out of range) and any photo that the one pass refuses, from the start.

- **Same numbers.** AMaZE already worked on this fixed tile lattice and the bands were windows of it. A tile now reads its
  own piece of the RAW as the same floats, and its result is rounded and coloured by the same operations.
- **Colour in single precision** (`m10rColourFast496.h`). A pixel ends as three bytes, so almost all are decided long
  before the last digits. Every value carries a bound on its error. A pixel whose bytes or counters could come out
  differently within that bound goes through the 4.90 code (`m10rColourRuns490.h`) instead: 0.08% of the pixels in a
  test with photo-like settings. The band loop uses this too.
- **Rounding to 16 bits** runs one channel at a time, so the compiler can use vector instructions.
- **Edges.** OpenCV's EA still makes the outer 16 pixels. It now demosaics only strips of the photo's edges; the first
  and the last band used to be done from side to side.

## Beside the render (`M10RBESIDE496`)

Scaling the RAW does not need the photo's white, and the RAW statistics and the white-balance probe end up only in the
JSON. They run on one more thread. The render waits for the scaled RAW before the demosaic, and for the rest after it.
Nothing outlives the render, also after a failure, so the RAW is never let go while it is being read.

The measurement of the RAW that the white selector uses (`M10RRawResponse2S`) stays where it was: the photo's white
needs it.

## Measured on a 4-core computer with the user's own 50 MP frame

| | 4.95 | 4.96 |
|---|---:|---:|
| Demosaic, colour and turned write | 1,070 to 1,121 ms | 830 to 903 ms |

The saving on the phone has not been measured. The JSON has `onePass496` (`status` is `applied` when the one pass drew
the photo, and `ms`) and `beside496` (what ran beside the render, and how long the render waited for it). With the one
pass, `amazeBandsMs` and the times in `nativeColour3I` are zero.

## Checks

- `host/exact496.cpp`, on host, ARM64 and under the address, undefined-behaviour and thread sanitizers:
  - `photo`: random photos of 64 x 64 to 1,923 x 763 pixels through `nativeDevelop496` against the band route's own steps, with
    all CFA orders, rotations, 1 to 8 workers and padded bitmaps. Picture and counters must be the same. One in ten is a
    call that must be refused, without a pixel drawn or a count changed; only a photo that turns out not finite may be
    left unfinished.
  - `colour`: single precision against the 4.90 code, a quarter of the settings far outside any photo.
- `patches/m10rruns490/host` still compares the band route's demosaic, colour and write with 4.89.
- The M10-R golden render pins the pictures. It now also asks which route each case took, because a refused photo would
  look the same.
- `M10RBeside496Test`, `M10RAmazeBorders496Test`.
- Deliberate faults, each noticed by one of these: a wrong division, a lost edge row, a wrong pixel where two runs meet, a
  pixel in the wrong turned row, a lost counter, a changed rounding, an error bound left out. Two more margins of the
  single-precision colour (`ROUND`, and the 0.25 limit) are wider than any tested pixel needed; they stay.

    bash patches/onepass496/host/build.sh SOURCE_TREE OUT g++ -w && OUT photo 1500 1 && OUT colour 600 1
