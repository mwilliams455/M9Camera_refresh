# M10-R chart colour removed (4.31)

M10-R chart colour (M10RCHARTCOLOUR417) is no longer applied, and it has no switch. M10-R photos and the live view render exactly as 4.29 rendered them with the switch off, which was the default. 4.30 had made it always on; that was a mistake, and 4.31 undoes it.

Each photo's sidecar records `m10rLookRevision` `M10RCHARTOFF431`. The old setting, if a phone still holds it, is not read.

## Why

The correction was fitted to one published M10-R photo of an X-Rite ColorChecker Digital SG (Fstoppers, "There's Something Magical About Leica: M10-R vs Fuji X-T3 and Sony a7R III"). That photo's own metadata shows it was not the camera's JPEG:

- it was rendered by Lightroom Classic 9.2.1, with Leica's DNG profile and Adobe's processing;
- its white balance was set by hand (Custom, 4850 K, tint +11);
- it was taken at 23:57, under artificial light, not the D50 daylight the fit assumed.

So the fit pulled M10-R mode towards Lightroom's rendering, not the M10-R's.

The check that settles it: five real M10-R RAW files, rendered through this renderer with the camera's own white, compared with the camera's own JPEGs (16 px tiles, median ΔE76, about 46,000 tiles):

| Colours | Chart colour off (4.29) | On (4.30) |
|---|---|---|
| All tiles | 1.03 (90th percentile 1.80) | 1.41 (4.57) |
| Greys | 1.01 | 1.06 |
| Reds, pinks | 1.12 | 1.83 |
| Skin, oranges | 1.45 | 3.70, 8% less saturated |
| Yellows | 1.11 | 1.88 |
| Greens | 1.02 | 1.66 |
| Cyans | 1.19 | 2.56 |
| Blues | 1.16 | 4.16, hue 8° off |
| Purples | 0.75 | 4.19 |

Every colour group moved away from the camera, and every one of the five photos got worse.

## Golden render

`scripts/ci/golden/expected-m10r.json` goes back to the values 4.11 to 4.29 pinned: all 26 photo cases and the 6 live view pins render exactly as before 4.30. The exposure meter pins never changed. The M9 colour and Monochrom pins are unchanged.

## Not changed

- The correction's code and its tests stay, so its history and tests keep their meaning; `enabled()` returns false.
- M10-R automatic white balance: unchanged, see `patches/m10rlookfixed430/README.md`.
- M9 and Monochrom.

## Regression coverage

`M10RChartOff431Test` replaces `M10RLookFixed430Test`. It checks that chart colour is off even when the old setting was on, that the live view key is the one used before 4.17, and that the M10-R settings screen has no switch.
