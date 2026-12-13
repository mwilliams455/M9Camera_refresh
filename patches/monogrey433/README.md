# Monochrom daylight grey weights (4.33)

Up to 4.32 Monochrom mode made its grey from eye brightness: the Y row of each phone's own DNG camera-to-XYZ (D50) matrix. A real 2012 M Monochrom has no colour filters, so it does not see colours the way the eye does. 4.33 makes the grey from weights on the phone's white-balanced X, Y and Z, fitted on two real M Monochrom photos of a ColorChecker. In daylight, blues print lighter and yellows and yellow-greens darker than before; skin, reds and neutral greys stay where they were.

Each Monochrom photo's sidecar records `monoGrey433` inside the grey-source block (`mmonochrome.source1d.xyzy1a.v1`): the revision `MONOGREY433`, the scene light in kelvin, the daylight strength, the weights on X, Y and Z, the weights on camera RGB, and the eye-brightness weights 4.32 would have used.

## The weights

Weights on white-balanced X, Y, Z (D50), summing to 1:

| Light | X | Y | Z |
|---|---|---|---|
| 6500 K and above (D65) | 0.12073 | 0.52503 | 0.35424 |
| 5000 K (D50) | 0.20466 | 0.52520 | 0.27014 |
| 3500 K and below (4.32, eye brightness) | 0 | 1 | 0 |

- Between 6500 K and 5000 K the D65 and D50 weights are blended, linearly in mired.
- Between 5000 K and 3500 K they fade to eye brightness, linearly in mired. At 3500 K and below, and when the light is unknown, the weights are exactly the Y row, so lamp-lit photos are bit-for-bit 4.32's.
- The light is the phone's own scene white (`SENSOR_NEUTRAL_COLOR_POINT` through the DNG matrices), the same one the renderer already used.
- The weights are scaled so the D50 white gives Y = 1, as the Y row does, so neutral greys keep their value and exposure and tone are unchanged on greys.

## Where they come from

Two real M Monochrom (2012, CCD) photos of a ColorChecker, without a filter. A Monochrom DNG holds one grey value per pixel, so the photographers' software could change only the tone curve, not which colours print lighter or darker; greys were read relative to each chart's neutral patches, which takes the tone curve out. Details and per-patch results: `docs/notes/LEICA_REFERENCE_CHARTS.md`.

- **Vieri Bottazzini, January 2014:** window daylight. App minus real, RMS 7.3–8.1 L*; blue −17, purplish blue −12, yellow +13, orange yellow +14, yellow green +12.
- **Richard Greenstone, May 2013:** 5000 K Solux lamps. RMS 4.0–4.3 L*; blue −7, purplish blue −7, yellow +6, orange yellow +5, yellow green +5.

A two-parameter sensor response (the KAF-18500 data-sheet curves with the red and blue curves scaled) was fitted on the 18 colour patches:

| Fitted on | Error on the first chart | Error on the second chart |
|---|---|---|
| (eye brightness, 4.32) | 7.3–8.1 | 4.0–4.1 |
| First chart only | 3.1–4.2 | **1.7–2.2** (not used in the fit) |
| Second chart only | **3.4–4.8** (not used in the fit) | 0.9 |
| Both (these weights) | 3.2–4.3 | 1.2–1.4 |

Ranges cover the flare assumed in each photo (0 to 5%) and the light assumed for the first chart (D65 or D75). The response was then expressed as weights on X, Y and Z for D65 and D50; the weights reproduce it within 0.7 L*.

## Why it fades under lamps

The weights depend on the light. Under tungsten the fitted response predicts reds, magentas and skin 8–10 L* lighter than eye brightness, but no real Monochrom photo under lamps backs that, so 4.33 does not apply it. On the fitted model, the fade from 5000 K to 3500 K is never worse than eye brightness at any light between 2600 K and 12000 K.

## Known trade-off: grain

The new weights draw more on the phone's blue channel, which collects the least light. Estimated on one phone's colour data, with shot noise in bright areas and read noise in the darkest ones, grain on a grey rises by about a quarter in bright areas and up to about half in deep shadows in daylight. In daylight the phone usually works at low ISO, where grain is smallest. The estimate ignores demosaicing and was not measured on a photo.

## Photo, DNG export and live view

- **Photo:** the native weighted render takes the new weights in place of the Y row.
- **Monochrom linear DNG export:** takes the same weights.
- **Live view and its meter:** `exportMonoPreviewY2A` returns the same weights for the preview frame's scene white; the shader uses them for the picture and the probe. The context is rebuilt when the phone's neutral changes.

## Golden render

The golden scenes are lit at about 4900 K (daylight strength 0.95), so all 7 Monochrom cases change on purpose and are re-pinned from 4.33. All 23 M9 colour cases, including the noise and look cases, are unchanged.

Patch greys in the `monochrom/patches` preview, 4.32 to 4.33 (output L*):

| Patch | 4.32 | 4.33 | Change |
|---|---|---|---|
| Neutral 8 / 6.5 / 5 | 91.0 / 78.4 / 59.4 | 91.0 / 78.4 / 59.4 | 0.0 |
| White, neutral 3.5, black | 99.1 / 35.6 / 12.9 | 99.0 / 35.4 / 13.2 | within 0.3 |
| Dark skin / light skin | 47.8 / 86.3 | 45.1 / 84.7 | −2.7 / −1.7 |
| Moderate red / red | 68.5 / 51.1 | 70.2 / 54.1 | +1.7 / +3.0 |
| Blue sky / blue flower / cyan | 62.8 / 72.1 / 66.7 | 68.8 / 79.1 / 72.2 | +5.9 / +6.9 / +5.5 |
| Purplish blue / blue | 50.2 / 30.1 | 68.0 / 55.4 | +17.7 / +25.3 |
| Yellow / orange yellow / yellow green | 96.2 / 91.1 / 88.9 | 86.5 / 81.8 / 77.3 | −9.7 / −9.3 / −11.6 |
| Foliage / green | 53.8 / 73.9 | 45.5 / 61.3 | −8.4 / −12.6 |

The golden patches are defined in the synthetic phone's camera RGB, and through its forward matrix several of them come out far more saturated than real ColorChecker patches (the yellows well outside any real surface), so the golden changes run about 1.5 to 2 times larger than on a real chart. On the ColorChecker's own reference colours, the 4.33 weights at this light move blue by +10 L*, purplish blue +8, yellow −7, yellow green −7, skin about −1 and red 0 (scene L*, before the tone curve). On the synthetic phone every weight on camera RGB is positive (D50: 0.48 / 0.32 / 0.72; D65: 0.37 / 0.27 / 0.89 on white-balanced R, G, B), so no colour can print below black.

## Tests

`MonoGrey433Test` (5 tests): the fitted weights; exact Y row at 3500 K and below and when the light is unknown; the fade; neutral greys keep their value at every light; in daylight a blue prints lighter and a yellow darker while a red stays close.

## Not changed

- M9 colour and M10-R modes.
- Monochrom tone curves, sharpening, toning, exposure planning and metering logic.
- Lamp-lit Monochrom photos (3500 K and below).
