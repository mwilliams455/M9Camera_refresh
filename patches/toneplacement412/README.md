# M9 colour brightness set by the exposure in 4.12

Until 4.11, every M9 colour photo was brightened or darkened after capture by TC20, a
normaliser that pulled the frame's centre-weighted median towards a fixed grey (0.0877 linear),
within ±0.5 EV. Real Leica M9 files show the camera does not do that: the ported pipeline
matches the M9's own JPEGs only when the photo is rendered as exposed. From 4.12 the photo
is rendered as exposed, and the brightness decision happens before the shutter, in the
exposure itself, where the live view already shows it.

## What changes

- **Photo (M9 colour only):** the renderer no longer applies TC20. It still measures it and
  records what it would have done (`toneBound1A.tc20WouldApplyEv412`), so sidecars stay
  comparable with 4.11.
- **Exposure:** a new step, `M9TonePlacement412`, uses the live view's existing neutral
  measurement (the same probe TC20's live preview used) to move the capture exposure:
  - **Band left alone:** if the scene's neutral median is between the target and 0.5 EV above
    it, exposure is not touched.
  - **Darken:** a median more than 0.5 EV above the target is brought down to that edge, by at
    most 1 EV. Example: the pale-wall photo of 9 December measured +0.82 EV, so 4.12 exposes it
    0.32 EV darker; 4.11 rendered it 0.5 EV darker.
  - **Lift:** TC20's own rule is kept. Below the target, exposure rises towards it by at most
    0.5 EV, and only within the highlight headroom left after the automatic lift.
  - **Smoothing:** the live tone smoother from TC20 is reused with bounds of −1 to +0.5 EV:
    at most 0.125 EV per 250 ms sample, a 0.04 EV deadband, and a lift only after four fresh
    samples over 0.75 s agree.
  - It moves shutter speed or ISO through the normal plan, so the live view shows it, AE lock
    holds it, and brackets are built around it. The automatic lift (`plan.autoEv`) is
    unchanged; the plan carries this step beside it in `autoPlacement2D.tonePlacement412`.
- **Live view:** it no longer applies a TC20 display gain, because the photo no longer has one.
  What it shows comes from the plan's exposure, as before.
- **Version:** 4.12-tone-placement, version code 27412.

## What does not change

- **M10-R and Monochrom:** different renderers and exposure paths. The step is limited to the
  M9 colour profile, and the golden renders confirm that both are pixel-identical.
- **The automatic exposure planner** (`M9AutoExposure2D`) and its decisions: it already
  judged exposures on probes without TC20.
- **Full manual exposure** (manual shutter and manual ISO): no placement. The photo is now
  rendered exactly as exposed; in 4.11 TC20 still moved it by up to 0.5 EV.
- **DNG files:** the RAW is whatever was exposed; the baseline exposure tag is unchanged.

Routes without an M9 exposure plan (other camera modes, ZSL, a non-zero phone AE
compensation) get no placement. Their photos are now rendered at the phone's own exposure,
which is what their live view already showed: the live view never applied TC20 there.

## Evidence: real Leica M9 files

Eleven Leica M9 DNGs with the camera's own JPEGs (firmware 1.176, ISO 160, exposure set
manually: EXIF exposure program 1, no exposure compensation) were rendered from their DNGs through the 4.11 M9
colour pipeline, as shipped and with TC20 at unity, and compared with the camera's JPEGs on
aligned tiles (CIE ΔE 1976). The files come from a public review gallery for personal use, so
they are not in this repository. SHA-256 of the DNGs:

```
d5d37b17187ac1c3df79940a8166e5728f1f856c789d7e6e3be3e124943aa8d7  YL1000842.DNG
e5ff12fffe0fc8cca3cbf74a27ec2aa11c7af8556d3925197d9f2457cd745b32  YL1000859.DNG
c363451b2fc1090bb52dab67d3d41d1555acbf771ed1df88d339be3ea9708c05  YL1000862.DNG
a88f5ecc2ab7f716a5671d40089806fc42314e382da73fd8036ea4a798daba28  YL1000870.DNG
eefe2d827577ea37bcb1c565687f14c98694338651536de85764bed73ab7671b  YL1000872.DNG
89dc92487b326bc2af11da4c5565471ac3a775bfbb93f9b289cb1a120acce898  YL1000876.DNG
61178f2960ec93c897164bd2d60f121808fbeae2fb0114998736ad2a96bb043d  YL1000880.DNG
c775265bb1fb0a2b05697aaf6f4bc47518d85339727c78b9b3a0a688449e8af7  YL1000886.DNG
672029f27b385add173b8565defb33b14214d0097f5d534febc842f8b6217316  YL1000887.DNG
270084184939f6090d102d6dfff9a8a3dbb8b3e4bbb7827302b664e03523de78  YL1000892.DNG
cbbd92eb8fa7e53662e49a44fc3d78fc473f0e22262c4ce70d5ea0d471a5fe51  YL1000896.DNG
```

| Frame | Exposure | Median vs target | TC20 wanted | TC20 applied | ΔE 4.11 (median / worst 10%) | ΔE 4.12 | L* shift 4.11 |
|---|---|---|---|---|---|---|---|
| YL1000842 | 1/250 f/2.8 | −0.09 EV | +0.09 | 0 | 0.31 / 1.63 | 0.31 / 1.63 | 0.0 |
| YL1000859 | 1/2000 f/2.0 | +0.39 EV | −0.39 | −0.39 | 8.16 / 9.68 | 0.48 / 3.13 | −7.9 |
| YL1000862 | 1/3000 f/2.0 | +0.31 EV | −0.31 | −0.31 | 5.50 / 7.37 | 0.63 / 2.08 | −5.4 |
| YL1000870 | 1/125 f/6.7 | +0.22 EV | −0.22 | −0.22 | 4.60 / 6.04 | 1.39 / 3.29 | −4.5 |
| YL1000872 | 1/125 f/5.7 | −0.40 EV | +0.40 | 0 | 0.69 / 3.58 | 0.69 / 3.58 | −0.2 |
| YL1000876 | 1/90 f/4.8 | +0.22 EV | −0.22 | −0.22 | 4.44 / 5.97 | 0.30 / 2.94 | −4.4 |
| YL1000880 | 1/90 f/8.0 | −0.61 EV | +0.61 | 0 | 0.44 / 1.47 | 0.44 / 1.47 | 0.0 |
| YL1000886 | 1/90 f/6.7 | +0.42 EV | −0.42 | −0.42 | 8.04 / 8.91 | 0.37 / 1.25 | −7.9 |
| YL1000887 | 1/90 f/5.7 | −0.17 EV | +0.17 | 0 | 0.43 / 1.45 | 0.43 / 1.45 | 0.0 |
| YL1000892 | 1/90 f/4.0 | +0.23 EV | −0.23 | −0.23 | 4.59 / 5.09 | 0.31 / 1.16 | −4.5 |
| YL1000896 | 1/90 f/4.8 | −0.30 EV | +0.30 | 0 | 0.49 / 1.50 | 0.49 / 1.50 | 0.0 |

- **TC20 only ever darkened.** Its highlight guard blocks lift whenever the brightest 0.2% of
  the frame is near white, which was true of all eleven. The six frames it darkened came out
  4.4–7.9 L* too dark in the mid-tones.
- **Without TC20 the pipeline matches the camera:** median ΔE 0.30–0.69 on ten frames, 1.39 on
  the eleventh. Across the set the typical median ΔE falls from 4.44 to 0.44.
- **The photographer's exposures placed the median from −0.61 to +0.42 EV around TC20's
  target,** and the camera rendered every one of them as exposed. That range is why 4.12
  leaves exposure alone up to +0.5 EV. With their clipped highlight tails,
  `M9TonePlacement412` would move none of these eleven frames (unit test
  `realM9FramesWithClippedTailsAreUnchanged`).

## Limits

- **The darkening edge comes from eleven frames.** They are daylight scenes from one camera,
  exposed manually, so they show where a photographer put the M9's exposure, not where its
  meter would have. Metered real-M9 files (exposure program 3, aperture priority) of bright
  scenes would test the edge.
- **How the phone's auto-exposure places scenes against this target** is known from one
  sidecar (the pale wall, +0.82 EV). Scenes the phone already exposes inside the band render
  brighter than in 4.11 by whatever TC20 used to take off, at most 0.5 EV.
- **The real-M9 test checks the renderer, not the placement.** Those files were exposed by the
  camera, so they show what to render; the placement rule only decides how to expose the phone.

## Checks

- **Real M9 files:** 4.12's renderer gives pixel-identical output to the TC20-off renders in
  the table above, for all eleven DNGs (compared at quarter size).
- **Golden renders** (`scripts/ci/golden/README.md`): all 23 M9 colour cases change on purpose
  and are re-pinned from 4.12. All 7 Monochrom cases and the M10-R photo, exposure-meter and
  live-view pins are unchanged. The plan case now renders exactly like the same RAW without a
  plan, and the harness checks that from 4.12.
- **Unit tests:** `M9TonePlacement412Test` (11) covers the band, the darkening limit, the lift and
  its headroom, invalid input, the smoother's bounds and confirmation, freshness of the published
  decision, and the plan snapshot. `M9PreviewBrightnessTest` (13) still passes: the live TC20
  measurement is unchanged. Both join CI's selected regression suites.
- **Whole app suite:** 1,214 tests; the 9 failures are in `MonoRawGainTest`, which fails the same
  way on 4.11 and is not one of CI's selected suites.
