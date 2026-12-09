# Live M9 colour reading moved into the photo renderer's terms in 4.14

4.12 moved the M9 colour brightness decision (`M9TonePlacement412`) from the photo to the
exposure. The decision reads the scene's neutral median from the live view's linear probe, but
its band and target come from the photo renderer's own measurements (real Leica M9 files
rendered through the M9 pipeline). The two do not read the same scene the same way.

## Evidence: three sidecars, two scenes

Each M9 colour sidecar records the live probe's neutral median at the shutter
(`pairedPixels2E.previewTc20WeightedMedian`, at the phone's reference exposure) and the photo
renderer's median of the same frame (`toneBound1A.measuredMedianBeforeIntent`, at the captured
exposure). Scaling the renderer's median to the reference exposure makes them comparable:

| Photo | Live median | Renderer median at reference | Live reads brighter by |
|---|---|---|---|
| 4.11, star on the tree, 11:56 | 0.1664 | 0.1396 | 0.25 EV |
| 4.12, star on the tree, 14:11 | 0.1454 | 0.1185 | 0.30 EV |
| 4.13, sofa with a window, 15:44 | 0.0763 | 0.0578 | 0.40 EV |

The sign is the same every time. 4.12 and 4.13 therefore darkened bright scenes too readily and
lifted dim ones too little. On the 4.13 sample the live view put the scene 0.20 EV below the
target and planned a 0.20 EV lift; the renderer measured it 0.60 EV below.

## What changes (M9 colour only)

- The live median is moved by `LIVE_READING_BIAS_EV` = 0.3 EV (the mean of the three) before
  `M9TonePlacement412.targetEv` decides: `targetEvFromLive(live, tail, autoLift)` calls
  `targetEv(live × 2^−0.3, tail, autoLift)`. The band, target, limits and smoothing are
  unchanged.
- The highlight tail is used as read. Its live and renderer values are not comparable (the
  renderer's is RAW-domain), and a tail read too bright only makes lifts more cautious.
- **What it does to the three samples:** the 4.12 star scene (+0.43 EV in renderer terms) is
  left alone instead of darkened by 0.23 EV; the 4.11 star scene is darkened by 0.12 EV instead
  of 0.42 EV; the 4.13 sofa scene gets the full 0.5 EV lift instead of 0.20 EV.
- **Diagnostics:** the decision records `liveBiasEv`, `photoMedian` and `photoMedianOffsetEv`
  beside the live `neutralMedian` and `medianOffsetEv`; the snapshot records
  `liveBiasRevision` `M9LIVEBIAS414`.
- **Installer check:** `patches/exactperf1a/package.py` requires `M9LIVEBIAS414`, `liveBiasEv`
  and `photoMedianOffsetEv` in the app from 4.14 on.
- **Version:** 4.14-live-bias, version code 27414.

## What does not change

- Monochrom, M10-R, every renderer (the golden render pins hold), the meter timing (4.13), the
  planner's lift, full manual exposure, AE lock and bracketing.

## Limits

- Three photos of two scenes. The difference ranged from 0.25 to 0.40 EV, so a fixed correction
  leaves up to about 0.1 EV on these. Its source (the live view reads the phone's processed
  preview, the renderer reads the RAW) is not yet pinned down; scenes with a bright window
  showed the largest difference.
- Each new M9 colour sidecar carries both readings, so the correction can be re-derived or
  replaced as samples accumulate.

## Checks

- **Unit tests:** `M9LiveBias414Test` (6): the 0.3 EV conversion and invalid input; the three
  samples (star scene left alone, brighter star darkened by 0.12 EV, sofa lifted 0.5 EV); the
  uncorrected tail still limiting a lift; both readings in the decision and snapshot JSON.
- `M9TonePlacement412Test` (11, unchanged: it works in renderer terms), `M9MeterLevel413Test`,
  `M9MeterTimingTest` and `M9PreviewBrightnessTest` pass.
- **CI's selected suites** (`scripts/ci/verify_tests.py --run`) and the golden renders.
