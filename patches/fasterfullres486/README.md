# M9Cam 4.86 · Faster M10-R and M9 photos, most of all at 50 MP

Based on 4.85. Version code 27499. No new switches, no change to any look, exposure or white balance.

## Where the time went

One 50 MP photo per mode on the test phone, 4.85, 23 December (ISO 640 to 800, indoors):

| M10-R step | ms | | M9 step | ms |
|---|---|---|---|---|
| Demosaic (AMaZE) | 2,074 | | Demosaic (AMaZE) | 1,143 |
| Noise and edge detail | 886 | | Quiet-colour noise step | 1,109 |
| Colour and tone | 706 | | Colour preparation | 1,086 |
| RAW preparation | 340 | | Colour and tone | 977 |
| Writing the picture | 314 | | RAW noise filter (GPU) | 965 |
| **Whole render** | **4,531** | | **Whole render** | **8,055** |
| JPEG encoding, after it | 1,136 | | JPEG encoding, partly alongside | 734 |

Same sensor, same algorithm, same 8 workers, yet the M10-R demosaic took almost twice as long as the M9's.

## Changes

**M10-R demosaic: the vector path (`M10RVECTOR486`).** AMaZE has a vector path and a scalar one, and arm64
builds only got the scalar one. 3.50 fixed that for M9 with `m9simd_portable.h`; the M10-R has its own copy of
AMaZE and never got it. It has now. 32-bit ARM keeps the scalar path. The photo record says which path ran
(`amazePath486`).

**M9 quiet-colour noise step (`NOISESTEP486`).** The lens-shading gain was interpolated from scratch four times
per pixel, and each median sorted its five values. The gain is now prepared once per row and the median uses
only minimums and maximums.

**M9 identity colour table (`IDENTITYHSM486`).** The M9 colour path looks every pixel up in a 90 × 30 table that
holds "no change" everywhere. `(1 - f) + f` is exactly 1 for every double from 0 to 1, so the lookup cannot
alter a bit; it is skipped when the whole table is identity. Any other table is looked up as before.

**A load that promised alignment it did not have.** `_mm_loadu_si128` in `m9simd_portable.h` took a `vint*`,
which lets the compiler use an aligned load. An x86 test build crashed on it for two of the four sensor
layouts. arm64 loads do not need alignment, so no phone photo was at risk. Fixed in the M9 and M10-R copies.

## Do the pixels change?

- **M9: no.** Both steps give every bit of the originals.
- **M10-R: very slightly.** The vector and scalar paths group some additions differently, which can tip a
  near-tie between two edge directions. On four of the user's 12.5 MP photos, after white balance and an sRGB
  curve but before the M10-R look, 95.5 to 96.8% of pixels were identical, 1.1 to 1.5% of samples moved by one
  level, 0.1 to 0.3% by more (18 at most), and the average colour moved by less than 0.002 of a level.
- The M10-R golden pins do not move: they were always rendered on the vector path. The phone now gives the
  output those pins check, which it did not before.

## Measured on the host

| | Before | After |
|---|---|---|
| M10-R demosaic, 4,096 × 768, 1 thread | 187–197 ms | 107–115 ms |
| M9 noise step, 4,096 × 1,536, 4 cores | 137–151 ms | 71–86 ms |
| M9 colour preparation, 4,096 × 1,536, 4 cores | 122–132 ms | 101–110 ms |

**Not measured on the phone yet.** If the ratios carry over, a 50 MP M10-R render would drop by about 0.8 s and
an M9 one by about 0.7 s.

Tried and dropped: a row-at-a-time vector version of the M9 directional chroma pass (exact, not faster), and
lookup tables for the noise curve (exact, no faster than the square root, 1.5 MB more memory).

## Also seen in those photos

- The 4.84 live meter works at 50 MP: 27 of 28 waiting frames got their exposure data, after 287 ms for the
  last one, and the photo used a viewfinder frame.
- This phone sends no early partial results at 50 MP (`partsPerFrame` 0), so that wait, about 330 ms after a
  frame is drawn, cannot be cut that way.
- The backlit rule was on and correctly stayed out: 0.3% of the frame was blown, and it needs 4%.

## Evidence

- `host/build.sh` + `host/exact486.cpp`: table lookup against shortcut on 60 million pixels, whole prepared
  frames, and the noise step against the frozen scalar reference. x86 and arm64 (qemu). CI runs both.
- `patches/largeraw381/host/amaze_window_parity381.py --arm64`: the arm64 library must equal the x86 SSE2 output
  byte for byte; the forced scalar build must still equal 3.80. The same was checked with clang for arm64.
- Existing noise-step parity, ThreadSanitizer and allocation-pressure checks, and the M9 and M10-R golden renders.
