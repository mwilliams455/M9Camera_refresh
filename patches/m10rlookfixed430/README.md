# M10-R fixed look (4.30)

> **Superseded by 4.31 (`patches/m10rchartoff431/README.md`).** The chart this correction was fitted to turned out to be a Lightroom render with a hand-set white balance, and on five real M10-R RAW files the correction moved every colour group away from the camera's own JPEGs. 4.31 removes it. The section on M10-R automatic white balance below still holds.

**M10-R chart colour** (4.17) is now always on in M10-R mode, and its switch is gone from the M10-R image settings. Photos and the live view both use it. The exposure meter keeps the uncorrected matrix, as before. M9 and Monochrom are unchanged.

What stays a setting in M10-R mode: contrast, saturation and sharpness.

## Why

This was the last test switch in M10-R mode, and the app is meant to work without fiddling with settings. The correction moves the app towards the one real M10-R chart available (Fstoppers, X-Rite ColorChecker Digital SG), measured on its 79 colour patches through this renderer, assuming the phone records colour accurately (from `patches/chartcolour417/README.md`):

| Assumed light | Off | On |
|---|---|---|
| D50 | median ΔE00 3.3 | 3.0 (about 3.1 on colours left out of the fit) |
| D65 | 4.3 | 3.3 |

- **Better:** blues (hue 8° off → 5°), purples and magentas (ΔE00 4.3 → 2.9), reds, greens, and skin and oranges. Skin and beige come out about 10% less saturated, the direction the chart asks for.
- **Unchanged:** cyans stay about 10° off. A 3×3 correction cannot turn them without turning skin and reds as well.
- **Worse:** yellows (ΔE00 2.9 → 3.6).
- **Greys and whites are unchanged:** each row of the correction sums to one in white-balanced sensor space.

## Golden render

The M10-R photo and live view change on purpose, so `scripts/ci/golden/expected-m10r.json` is re-pinned from this stage:

- **photo:** all 26 cases changed. Every case keeps its white-balance path and output size, and the 50 MP chart still matches the 12.5 MP chart within 0.26 code values per patch.
- **live view:** all 6 pins changed, since the live view takes the photo look.
- **exposure meter:** all 6 pins unchanged. The meter keeps the uncorrected matrix, so exposure decisions are as before.

The M9 colour and Monochrom pins are unchanged: neither uses this class.

## Not changed: M10-R automatic white balance

M10-R mode carries a port of the M10-R's own automatic white balance selector, recovered from its firmware, with a guard that keeps its temperature within 12 mired of the phone's white and takes the phone's tint (WBGUARD160). On the phone it never runs. Every automatic M10-R photo uses the phone's own white (`m10rPhotoWhiteBalance.status` `BASELINE`, reason `NO_USABLE_STREAM_PROFILE`). The reasons:

- **The RAW frame is never bound to its camera.** The selector runs only when the RAW frame is proven to come from a known physical camera (`rawBinding4A.status` `IMAGE_AND_SOURCE_RESULT_BOUND`). That proof needs a `M10RRawBinding4A.CameraContext`, with the camera inventory (`M10RRawCapabilities4A.Snapshot`), attached to the capture request's tag. Nothing in the app creates either. The M10-R import (3.73) brought the classes but not the code that builds them, and `M10RExposureCamera1C.viewfinderContext` is never assigned. So every photo records `IMAGE_AND_RENDERER_RESULT_BOUND_SOURCE_UNPROVEN` with `requestContext` `request_context_unavailable`, on every phone. The live view's M10-R white (`M10RLiveWhite161`) returns early for the same reason.
- **The golden render does not see this.** `M10RGoldenRenderTest` attaches a `CameraContext` to its request itself, so its bound cases take the selector path the phone never reaches. Only its `white-unbound` case matches what the phone does.
- **Even when bound, the selector needs a sensor adapter.** Its classification table is in M10-R sensor terms. The one registered adapter (`m10r_wbselector3y/peer_stream_profiles.json`, `october_peer_sequences_v1`) belongs to one recorded phone camera; any other camera would fall back to the phone's own calibration.
- **Its last recorded use on the phone gave casts.** The guard's notes record three 15 Ultra captures under tungsten where the selector's white was 0.003–0.004 uv greener than the phone's (magenta neutrals), and once 18 mired warmer (a blue cast).
- **No real M10-R reference under lamps exists here** to check it against. The 17 real M10-R RAW files are daylight, dusk and neon.

## Limits

- **One reference photo:** the correction is fitted to one review photo whose light and camera settings are unknown.
- **The phone's own colour error is not corrected** by this stage.
- **DNG colour profiles are unchanged:** a RAW editor shows the plain M10-R colour.
- **There is no way to turn it off** in the app any more. The renderer still takes it as a flag, so a later version can bring a switch back.
