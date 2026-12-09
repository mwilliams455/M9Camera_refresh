# M10-R firmware tone input level in 4.11

M10-R photos now reach the firmware tone tables at the level the camera's own JPEGs show. The
empirical lightness curve that made up for the wrong level, TONECAL1A, no longer runs on photos.
Compared with camera-made M10-R JPEGs, greys now match within ±0.2 L* at every brightness, and
oranges and yellows are within 2.5% of the camera's saturation. The exposure meter is unchanged, so the phone
exposes every scene exactly as in 4.10.

## Why

The M10-R tone tables are exact firmware bytes (`contrast4B.exactFirmwareTableBytes`), but the
level of the signal entering them was never established (`contrast4B.hardwareSignalScaleProven`
is false). The renderer scaled the RAW so that the sensor's white level was full scale. That
renders greys about 2.6 L* too bright in the mid-tones (+2.4 to +2.7 at L* 20–60 on the five
photos below), so the 3.73 import added TONECAL1A after the
8-bit image: a fixed lightness curve, labelled "Empirical post-output lightness calibration, NOT
firmware", fitted to the grey patches of three Photography Blog sample photos at Standard
contrast. It lowers lightness by about 1.1 L* at L* 10, 3.1 at mid-grey and 1.3 at L* 90.

That curve has the wrong shape and runs after the tone tables at every Contrast setting:

- at Standard it takes about 0.5 L* too much off the mid-tones and too little near white;
- because it changes only lightness, colours still pass through the per-channel firmware tone
  curve at the wrong level, which left oranges and yellows 3–5% over-saturated (1.033 and 1.054
  times the camera's chroma; 1.024 and 1.019 in 4.11);
- at Low and High contrast, where it was never fitted, it is off by up to 0.9 L*.

## What changes

- `M10RNativeRenderer.PreparedColour.displayInputScale()` multiplies the signal by
  `FIRMWARE_TONE_INPUT_SCALE` = 15000/16383 (−0.127 EV) before the tone tables. 15000 is the
  M10-R's DNG WhiteLevel and 16383 the full 14-bit range: the firmware tables take the signal on
  the full 14-bit scale, where the sensor's white sits at 15000.
- Every rendered look goes through that function, so they all change together: the photo, the
  live view (its lookup table is sampled from the renderer), the perspective-corrected photo and
  the look stored in the DNG.
- TONECAL1A no longer runs on those looks: the line that applied it is gone from
  `m10rColour3I.cpp` and `m10rColour3H.cpp` (the photo kernels), and `m10rRender.cpp` applies it
  only when asked.
- The exposure meter keeps its arithmetic exactly. Its probes already used the unscaled matrix
  (`copySourceToTargetCamera`); they now ask the kernel for TONECAL1A explicitly
  (`meterToneCal1A`, true only for the meter's context), so the evidence the exposure policy sees
  is unchanged.
- The Contrast and Saturation menus are unchanged: each still picks its firmware table or factor.
- The sidecar records `toneInput411` (multiplier, offset, source), splits `targetNeutralScale`
  into `unitGreenMultiplier` and `firmwareToneInputMultiplier`, marks `toneCal1A` as retired
  except for the meter, and no longer names TONECAL1A in the output-placement fields.
- White balance, the colour matrices, CC1/DG order, detail, RAW data in the DNG, and the M9 and
  Monochrom cameras are untouched.

## Evidence

### Against camera-made M10-R JPEGs

Five DNG + JPEG pairs from a public M10-R sample gallery, all made by the camera (firmware
10.20.23.49, Contrast, Saturation and Sharpness all Normal in the EXIF). Each DNG was rendered
through `M10RNativeRenderer.render` on the host with the camera's own white balance (the DNG's
AsShotNeutral), its colour matrices and white level, at Standard settings, and compared with the
camera's JPEG after alignment. The files are not in the repository:

| Photo | DNG SHA-256 | Camera JPEG SHA-256 |
| --- | --- | --- |
| Street memorial, ISO 100, 1/125 s | `1faaaef3bda45f8bbe6f5950a134b09c22cf99c57fbbc1ba17bda67c2582fac5` | `23d6d183322e3f30fc246bd3e3846fa44d41be4ea9d750117e5a92f244f2d3e5` |
| Overcast beach, ISO 100, 1/2000 s | `5aa08de998ae7516966fcbd29a84861add3321b85a48f42db3587a4f0e5d8683` | `c337860d83fe00bed3626a3810170d811d0a14830c44a0364ce8372d01d5af18` |
| Phone box, ISO 100, 1/750 s | `8242c3d207c4381d257a6ed170ea29895afcc9edd8f6998e230ca25ce89a69aa` | `030b47dda0dc1c49caba589d8205de12b8116138b3f3db7e988912e9f8c2ca4d` |
| Orange wall, ISO 100, 1/360 s | `3f53e0b9c36e020f1304e2a6196f82064e142e9ba5a429dce614653f058ac373` | `d3e1270cb2f452ded82bf76b4def09abad4b2f5c8b7c9cf1288e4ac67718762d` |
| City at dusk, ISO 5000, 1/180 s | `352ed6dd758d76147da4d640830a7163880e18d7609b7985cf5daec9391424ea` | `38fa64d3599c002c74e2d13ed9de179caab79c64b846d8625b816ffbee92f270` |

Median colour difference (CIE76 ΔE on 64 × 64-pixel blocks), lightness difference and chroma
ratio (app / camera, blocks with chroma above 10):

| Photo | 4.10 ΔE | 4.11 ΔE | 4.10 dL* | 4.11 dL* | 4.10 chroma | 4.11 chroma |
| --- | --- | --- | --- | --- | --- | --- |
| Street memorial | 1.06 | 0.93 | −0.37 | −0.04 | 0.995 | 1.018 |
| Overcast beach | 1.13 | 0.99 | −0.16 | +0.02 | 1.132 | 1.065 |
| Phone box | 1.37 | 1.15 | −0.16 | −0.16 | 1.037 | 0.993 |
| Orange wall | 2.62 | 1.08 | −0.46 | −0.13 | 1.053 | 1.023 |
| City at dusk | 1.25 | 1.05 | −0.04 | +0.09 | 1.041 | 1.034 |
| All blocks | 1.25 (worst 10%: 2.79) | 1.03 (worst 10%: 1.80) | | | | |

Grey blocks, lightness difference by camera L*:

| L* | 0–10 | 10–20 | 20–30 | 30–40 | 40–50 | 50–60 | 60–70 | 70–80 | 80–90 | 90–100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4.10 | +0.01 | +0.13 | +0.08 | −0.13 | −0.47 | −0.53 | −0.35 | −0.53 | −0.40 | +0.35 |
| 4.11 | +0.12 | +0.12 | +0.06 | −0.02 | +0.01 | −0.09 | −0.12 | −0.14 | −0.18 | −0.18 |

How the level was found: with TONECAL1A off, the input was scaled by 0, −0.10 and −0.20 EV.
The level at which each photo's lightness matched the camera came out at −0.117 to −0.130 EV
for all five, including the ISO 5000 night photo; 15000/16383 is −0.127 EV. The same five photos
also showed that the current order of the output matrix and the tone curve is right: swapping
it raised the worst 10% to ΔE 5.2.

### Contrast settings

No camera JPEGs at Low or High were available. On the same five DNGs, 4.11 minus 4.10:

| Contrast | Mid-tones (L* 30–60) | Near white | Chroma |
| --- | --- | --- | --- |
| Standard | +0.2 to +0.55 L* | −0.4 L* | −2.6% |
| Low | +0.8 to +0.9 L* | −0.5 L* | −2.4% |
| High | −0.7 to −0.8 L* at L* 20–40, +0.25 to +0.5 at L* 50–80 | −0.4 L* | −2.4% |

### Exposure meter and live view

A host check rendered a 64,000-colour grid through the exposure meter's context and the live
view's context (`exposureContext1B` and `previewContext1A`) at Low, Standard and High contrast,
with Standard and High saturation, in 4.10 and 4.11. All six meter outputs are byte-identical
between the two versions. All six live-view outputs change, in the same direction as photos
(mean output code 142.7 → 144.5 at Standard contrast and saturation).

This check is now part of the M10-R golden render in CI (`theExposureMeterAndLiveViewRenderAsPinned`):
the meter's six outputs are pinned from 4.10 and the live view's from 4.11. Run on the 4.10 tree,
it matches all six meter pins and fails all six live-view pins.

### Golden render

The M10-R golden render (`scripts/ci/golden`, M10RGOLDENRENDER410) changes in all 26 cases, as
intended, and is re-pinned from 4.11. Every case keeps its white-balance path and size, its
self-checks pass, and the 50 MP chart still matches the 12.5 MP chart (0.28 code values). The
M9 golden render does not change.

## Tests

- The 53 M10-R unit tests pass, and so do the 799 tests of CI's selected regression suites.
- `host/tone_parity411.py` (CI step "against 4.10 (TONECAL1A removed)") builds the M10-R native
  RAW reconstruction and colour kernel of 4.10 and of the candidate with the 3.97 fixtures.
  RAW reconstruction must be identical. The colour output must differ, and must match 4.10 byte
  for byte (21 MB over the 3.97 grid of sizes, matrix orders, saturation words and clipping
  cases) once TONECAL1A is applied again to each pixel. The tone cache must no longer be used.
  From 4.11 the 3.97 comparison covers 3.96 to 4.10, and this step covers 4.10 onwards.
- The stage applies to the pinned 4.10 tree and gives the pinned 4.11 fingerprint.
- CI builds the app with the stage, runs the regression suites and both golden renders. The
  native gate still compares only the libraries that existed in 3.64; the M10-R libraries are
  built from this source, as in 4.08.

## Limits

- Five photos, all daylight or street light, all Standard settings, all firmware 10.20.23.49.
  The Low and High contrast results rest on the same input level; they were not compared with
  camera JPEGs.
- What remains against the camera's JPEGs is small and not addressed here:
  - the camera renders its own recorded white (the DNG's AsShotNeutral) with a faint, constant
    green-yellow tint (a* −0.7, b* +0.7), which the app renders as pure grey. Its firmware source
    is unknown;
  - by hue, chroma stays within 2.5% of the camera's for reds, oranges and yellows; blues and
    purples stay about 4% more saturated and cyans about 5% less;
  - in the phone-box photo a few of the brightest clouds match slightly less well than in 4.10.
- On the phone the M10-R look starts from the phone's RAW, not an M10-R's. This change places the
  phone's white level where the M10-R's sits in the firmware tables, the same convention as for the
  real camera's files.
- The exposure meter still sees TONECAL1A by design. Bringing it onto the firmware level would
  change exposure decisions and is left for a separate change.
