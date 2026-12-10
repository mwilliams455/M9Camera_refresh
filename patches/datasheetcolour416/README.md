# M9 sensor colour test (4.16)

An optional switch in the M9 image settings, **M9 sensor colour (test)**, off by default. With it off, M9 colour photos and the live view are computed exactly as in 4.15.

With it on, M9 colour mode changes in two ways:

1. **The virtual M9 sensor comes from the sensor's data sheet.** The app normally models the M9 sensor with the two ColorMatrix entries from real M9 DNG files. The switch replaces them with matrices fitted to the Kodak KAF-18500 colour response curves (data sheet Rev. 2, April 2015, Figure 6). For each of CIE A and D65, the matrix is the white-preserving least-squares fit from XYZ to KAF-18500 RGB over the 24 ColorChecker patches. They are interpolated by scene temperature as the DNG matrices are.
2. **A fitted correction is applied to the white-balanced M9 values.** The 3×3 correction keeps white white (each row sums to one). It was fitted so that a simulated ColorChecker under tungsten matches one real M9 ColorChecker JPEG from a published review. The fit used Standard contrast, Medium high saturation and the tungsten guard off.

Photos and the live view use the same matrices. A still keeps the switch position it had when the shutter was pressed. Each photo's sidecar records it as `m9DataSheetColour416`.

## What the test showed, and what it can't show

Measured on the 11 colour patches that aren't clipped in the real JPEG, rendering a simulated chart through this build's code and assuming the phone records colour accurately. Each render's white was matched to the real chart's greys.

| | Median ΔE from the real M9 chart |
|---|---|
| Switch off (4.15 colour), Standard saturation | 8.0 |
| Switch off, Medium high saturation | 8.8 |
| Switch on, Medium high saturation | 4.5 |
| Switch on, estimated for colours the correction wasn't fitted to | about 5 |

The last row comes from refitting the correction with each patch left out in turn.

- **Not a close match:** ΔE 4.5–5 is still a visible difference side by side. Foliage and purple stay about 15–25% too weak, and dark skin and magenta stay off.
- **One reference photo:** the correction is fitted to one review camera whose settings are unknown. If that camera was set unusually, the correction builds that in.
- **Tungsten only:** the correction was fitted under tungsten. Daylight is untested, and the fluorescent chart from the same review could not be used.
- **The phone's own colour error isn't corrected:** if the phone records colour inaccurately, that adds to the difference.
- **DNG files are unchanged:** their colour profile still uses the M9 DNG matrices, so a RAW editor won't show the test colour.
- **Monochrom and M10-R are unchanged.**

The data sheet curves, the fits and their limits are in `docs/notes/M9_SENSOR_KAF18500_NOTES.md`.

## Regression coverage

`M9DataSheetColour416Test` checks that:

- the switch is off by default and when its setting can't be read;
- with it off, the sensor matrices and the colour bridge are exactly those of 4.15;
- with it on, the data-sheet matrices carry their illuminant's white to the sensor white;
- the correction keeps white white;
- the composed bridge and the per-pixel trace agree.

The golden renders run with the switch off and must stay pixel-identical to 4.15.
