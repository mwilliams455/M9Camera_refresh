# M9 lamp white test (4.19)

An optional switch in the M9 image settings, **M9 lamp white (test)**, off by default. With it off, or with any white balance setting other than auto, M9 colour photos, their DNGs and the live view are computed exactly as in 4.18.

With it on and auto white balance selected, the M9 white comes from the photo's own RAW instead of the phone's reported white, and keeps the mild orange warmth a real M9 left under lamps:

- **Estimate.** The RAW is read as 2×2 superpixels on a grid of about 256 columns inside the zoomed crop, with black removed and the capture's lens shading applied. Superpixels with any clipped photosite, or too dark to measure, are skipped. Starting from the grey-world average of the brighter half, the search keeps the samples within a log-chroma distance of 0.12 of the current white and repeats up to 8 times. It needs at least 400 usable samples and a grey cluster of at least 100.
- **M9 warmth.** The render neutral is the estimate divided by a fixed keep ratio (R ×1.1603, B ×0.8754), so neutral surfaces land at the warmth of the greys on the real M9 tungsten chart (about a* +4.4, b* +10) instead of fully neutral. 4.32 refits this ratio on a grey card's neutral patches (R ×1.1478, B ×0.8472): the 4.19 fit added the warmth at hue 53°, peach-pink, instead of 66°; see `patches/lampwarmth432/README.md`.
- **Daylight fade.** The estimate's colour temperature, from the phone's own calibration, sets a weight with the same ramp as the tungsten guard: none above 4500 K, full at 3200 K and below. The white is blended in log space between the phone's white and the lamp white by that weight. Outdoors the phone's white is used unchanged, matching the 11 real M9 daylight JPEGs, whose whites stay close to neutral.
- **Fallbacks.** The phone's white is used, and the sidecar names the reason, when the RAW can't be read, the estimate fails, the estimate is more than 0.5 in log chroma from the phone's white, the calibration can't be read, or the weight is zero.
- **Where it applies.** The photo is estimated on the render worker from the queued RAW, and the result is used for the colour render, the tungsten guard, golden browns and the DNG's AsShotNeutral, so the DNG opens with the same white. EXIF still reports auto white balance.
- **Live view.** With the switch on, a 128×96 readback of the raw preview is taken every 500 ms, mapped back through the preview's reported tone curves and colour transform, estimated the same way and smoothed (log EMA, alpha 0.35, discarded after 3 s or on a camera change). It shares the one-readback-at-a-time rule with the meter and evidence probes and never submits with the switch off.

A photo keeps the switch position it had when the RAW was queued, like the other M9 look settings. Each photo's sidecar records the estimate, weight, reason and resulting neutral as `m9LampWhite419`, or `false` when the stage didn't run.

## Why

With auto white balance under lamps, the phone's own white rendered the user's room with a yellow-green cast and teal-green walls. The only real M9 photo under lamp light (the ePhotozine tungsten chart) shows a mild orange warmth instead. Tested in scratch on three of the user's RAWs before building; the numbers are in `docs/notes/M9_SENSOR_KAF18500_NOTES.md`.

## What the test showed, and what it can't show

The three RAWs, rendered through this build's code with the M9 sensor colour and golden browns switches on, tungsten guard off, Standard contrast and Medium high saturation. Whites are the room's white and grey objects, as ΔE76 from the real M9's lamp-light grey:

| Photo | Estimate | Weight | Phone's white | Lamp white |
|---|---|---|---|---|
| 06:38 | 3240 K | 0.997 | 4.6 | 2.5 |
| 08:17 | 3336 K | 0.970 | 10.0 | 0.9 |
| 08:22 | 3377 K | 0.949 | 11.7 | 3.5 |

- **The blue wall** goes from teal-green to near grey or blue-grey.
- **Yellows are clearly weaker** than with the phone's white: chroma 51 against 73 on a yellow chair, 61 against 77 on a yellow toy.
- **Skin** comes out at hue 50–51°, against 54° on the real M9 chart and 61–62° with the phone's white. On the chart, golden browns lands 5° the other way (59° against 54°), so it was not re-tuned.
- **Shadowed fur lit by a screen** came out pinkish in one photo.
- **The estimator** reproduced the scratch Python estimate within 0.3% on all three RAWs and took 18–90 ms per photo on the host.
- **Not tested:** other rooms and lamps, scenes with no white or grey surfaces (the estimate may follow the dominant colour), the live-view estimate on a device, and the tungsten guard with this white (the warmer white makes the guard act more strongly).
- **Phones without the controlled live view** get the lamp white in photos but not on screen.
- **The phone's own colour error isn't corrected.**

## Regression coverage

`M9LampWhite419Test` checks that:

- the switch is off by default and when its setting can't be read;
- the estimate finds the grey cluster among coloured surfaces, and fails with too few samples or no grey cluster;
- the weight follows the tungsten guard ramp, and the blend gives the phone's white at 0 and the lamp white at 1;
- lamp light gives the lamp white, daylight gives the phone's white, and an estimate far from the phone's white is refused;
- auto white carries the lamp neutral, keeps "AUTO" as its saved value, changes its cache identity, and refuses presets and invalid neutrals;
- the RAW sampler handles all four CFA layouts, black level, lens shading, clipping and zoom;
- the photo stage writes its audit, and falls back safely on a packed frame or a missing frame;
- preview pixels are mapped back to sensor values;
- live estimates are smoothed, expire and reset on a camera change.

The golden renders run with the switch off and must stay pixel-identical to 4.18.
