# M10-R chart colour test (4.17)

> **Removed in 4.31 (`patches/m10rchartoff431/README.md`).** The Fstoppers chart was not the camera's JPEG: its metadata shows a Lightroom Classic render with white balance set by hand (4850 K, tint +11), taken at 23:57 under artificial light. On five real M10-R RAW files compared with the camera's own JPEGs, this correction made every colour group worse (median ΔE 1.03 to 1.41). The tables below compare against that Lightroom render, not against the M10-R.

An optional switch in the M10-R image settings, **M10-R chart colour (test)**, off by default. With it off, M10-R photos and the live view are computed exactly as in 4.16.

With it on, a 3×3 correction is applied to the virtual M10-R sensor values after white balance, before the M10-R firmware colour processing. The correction keeps white white (each row sums to one). It was fitted so that a simulated X-Rite ColorChecker Digital SG, rendered through this renderer, matches one published M10-R photo of that chart (Fstoppers, "There's Something Magical About Leica: M10-R vs Fuji X-T3 and Sony a7R III"). The fit assumed D50 daylight, Standard contrast and Standard saturation.

The correction applies to the rendered look only: photos, the live view and the perspective DNG look. The exposure meter keeps the uncorrected matrix. A still keeps the switch position it had when the shutter was pressed. Each photo's sidecar records it as `m10rChartColour417`.

## What the test showed, and what it can't show

Measured on the chart's 79 colour patches, rendering a simulated chart through this build's code and assuming the phone records colour accurately. Each render's white was matched to the real chart's greys, and the real photo's uneven light was modelled from its own grey patches. Four glare-affected black patches were left out.

| Assumed light | Switch off | Switch on |
|---|---|---|
| D50 | median ΔE00 3.3 | 3.0 |
| D50, colours left out of the fit (five folds by hue) | — | about 3.1 |
| D65 | 4.3 | 3.3 |

By hue group, at D50:

| Colours | Switch off | Switch on |
|---|---|---|
| Blues | ΔE00 3.5, hue 8° off | 2.6, hue 5° off |
| Purples, magentas | 4.3 | 2.9 |
| Reds | 2.5 | 2.1 |
| Skin, oranges | 3.3 | 3.1 |
| Greens | 2.7 | 2.2 |
| Cyans | 4.2, hue 9° off | 3.4, hue still 10° off |
| Yellows | 2.9 | 3.6 (worse) |

- **Cyans are not turned.** A 3×3 correction that turns the cyans by 9° also turns skin and reds by about 15°. Turning cyans alone needs a hue-selective adjustment, which this stage does not add.
- **One reference photo:** the correction is fitted to one review photo whose light and camera settings are unknown. If that camera was set unusually, the correction builds that in.
- **The phone's own colour error isn't corrected:** if the phone records colour inaccurately (for example the green white reading under warm light), that adds to the difference.
- **DNG colour profiles are unchanged.**
- **M9 and Monochrom are unchanged.**

## Regression coverage

`M10RChartColour417Test` checks that:

- the switch is off by default and when its setting can't be read;
- a still uses the setting frozen at the shutter;
- with it off, the matrix and the live view key are exactly those of 4.16;
- the correction keeps white white;
- it is applied in white-balanced sensor space.

The golden renders run with the switch off and must stay pixel-identical to 4.16.
