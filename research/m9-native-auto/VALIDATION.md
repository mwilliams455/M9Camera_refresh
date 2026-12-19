# What would justify retiring the M9 chart correction?

19 December 2026 · [Research index](README.md) · [Indoor white-balance work](FIX.md)

**Keep H in the current renderer for now. Test its removal on the same RAW with the same white.** A first comparison can proceed while independent red and blue calibration continues. A global change needs evidence on physical sensors under different lights. In particular, warm LED and tungsten can give opposite answers even when the light has the same white point.

H is the app's historical 3 × 3 colour correction, fitted using 11 usable colours in one tungsten review JPEG with Medium High saturation on the app side. Its origin is documented in [the earlier comparison](CHART.md). It is separate from Tungsten Guard, extra lamp warmth and sensor calibration. No evidence here establishes that Leica used H. This study compares the complete production multiplier H B against B, the same white-normalised Kodak conversion. The earlier experimental blend carried one third of that difference. The newer native conversion already omits H and changes other terms.

## Physical tests that would settle the question

| Test | What to keep fixed | What it decides |
|---|---|---|
| Capture a reference | Photograph the same skin, neutral and colour patches under the same light. Use a physical Leica M9 with DNG and straight-out-of-camera Standard sRGB JPEG where available. Match brightness on an unclipped neutral and record the settings. | A grey target checks cast. A paired M9 shows how much colour and warmth to retain. An uncertified card can serve as a shared subject. |
| Isolate colour | For each phone DNG, set white once from a reliable neutral and replay H on and off. Repeat with the same frozen M9 Auto decision per pair. Keep manual and Auto reference images separate. | Does a difference come from colour conversion, Auto, or their interaction? |
| Test generalisation | Include the main camera, a second physical RAW module and ideally another phone. Cover daylight, a genuine filament lamp, warm and cool LEDs, fluorescent and mixed light. Include multiple skin tones and an unclipped exposure bracket. Reserve new scenes for scoring. | Look for failures by sensor, light, skin tone and exposure. A repeated room or several models of one sensor cannot establish portability. |
| Test the replacement | Compare the proposed native conversion separately against both baselines on the same frames. Test Standard first, then Medium High. Hold contrast, hue adjustments and exposure equal within each comparison. Leave flash and Tungsten Guard off. | Does the intended final conversion still benefit skin, reds, oranges, yellows, greens, cyan and blue? |
| Check release behaviour | Repeat captures to estimate variation. Check live preview, JPEG and an embedded-profile DNG rendering in a compatible viewer, including transitions between lights. | Check colour consistency, clipping and abrupt white or hue changes. |

**Decision rule.** Compare signed a* and b*, skin hue and chroma, neutral cast, lightness and per-patch errors against the physical M9. Use repeated captures to set tolerances before examining held-out frames. Remove H globally only if the candidate improves or preserves colour and shows no material regression on skin, neutrals or important individual lights and sensors. Report the worst groups alongside averages. A shared object can establish relative agreement without a certified chart. Absolute colour accuracy requires known reference values under the test light.

The smallest informative pilot is the same neutral, coloured patches and skin at a window, under a filament bulb and under a similarly warm LED, on the main and a second module. A matched M9 comparison in these three conditions would directly test the disagreement below. The existing webcam card alone cannot define the desired skin hue.

## Removing H on the existing phone RAWs

[Replay](h_raw.py) · [Measurements](evidence/h_raw.csv) · [Prior routing controls](evidence/fix_raw.csv)

We used the 16 scored, digest-checked DNGs from one main-camera calibration. We withheld scored blocks from the starting-white and firmware-derived Auto estimators, forced nearest projection and froze the result within each pair. The replay used neighbouring Bayer superpixels, firmware colour tables and paired chroma, then the app's 7° Golden Browns maximum and Oranges. A second run omitted both adjustments. These are pre-JPEG region measurements. The seven indoor greys are candidates. The three lamp skin samples are hands or forearms.

| Original exposure, Standard | H on | H off | Mean change |
|---|---:|---:|---:|
| Indoor grey chroma, 7 regions | 1.28 | 1.35 | +0.08 |
| Lamp skin hue, 3 regions | 34.02° | 40.82° | +6.80° |
| Window skin hue, 2 regions | 56.39° | 64.63° | +8.24° |
| Other skin hue, 6 regions | 57.38° | 66.17° | +8.79° |

Differences use unrounded values. All 11 skin regions moved towards yellow at −1, 0 and +1 EV for all four combinations of Standard and Medium High saturation and contrast, with and without the two hue adjustments. These are rescalings of the same samples. With Standard contrast, the mean lamp shift was +6.80° at Standard saturation and +6.67° at Medium High. With both controls at Medium High it was +5.52°. With the earlier full-grid lamp treatment at Standard it was +6.90°. The experiments establish direction, with no physical reference for correctness.

We separately varied the divisor for R/G or B/G by ±3% before projection and reran Auto on the masked grid. The starting sample selection stayed fixed. Corrected RAW and the final white share a basis. The matrix lookup uses the corrected final white. Among the seven grey scenes, the number hitting the firmware limit varied from one to four. The lamp skin shift from H removal persisted at +6.70° to +6.99° across the four perturbations. These divisors are sensitivity tests. We did not measure a 3% error in the phone.

## Why the lighting and the reference matter

[Simulation](h_test.py) · [All groups and individual models](evidence/h_pairs.csv) · [Matched spectra](h_light.py) · [Paired outcomes](evidence/h_light.csv)

We used 44 measured daylight spectra, 137 commercial LEDs, 39 commercial fluorescents, ten blackbody sources from 2350 to 4250 K and eight mixtures. Five plausible responses share the main calibration. Seven further models use published phone responses and synthetic matrix pairs, with an inverse-matrix approximation for B as in [the original controls](CHART.md#boundaries-of-the-result). They represent 12 hypotheses across eight matrix pairs. The 2,856 light and model combinations are simulations. The lamp database contains more LEDs than other sources.

Each simulation supplies the true sensor neutral. The lock comparison uses it directly. Auto projects it to the nearest native white and runs the reconstructed no-flash M9 estimator on a fixed 600-block scene at brightness input 358. We held the resulting white fixed within each H pair. Scores use 960 separate skin spectra, 99 IES evaluation colours and one grey. We used 0.5× exposure, Standard sRGB and no optional hue adjustments. Each error is the mean distance in the CIELAB a*, b* plane. Smaller means closer to that model. Lightness is excluded.

| Reference and white | Main hypotheses, skin on → off | Seven other models, skin on → off | Other models, colours on → off |
|---|---:|---:|---:|
| Nominal KAF response, neutral lock | 2.67 → 3.46 | 3.00 → 2.21 | 3.91 → 2.85 |
| Nominal KAF response, Auto | 4.84 → 5.21 | 4.71 → 5.26 | 5.54 → 5.00 |
| M9 colour matrices, Auto | 7.52 → 5.13 | 7.76 → 5.32 | 8.39 → 5.83 |

The main target combines the nominal KAF-18500 response with an M9 matrix white. The alternative also uses the M9 matrices for colours, including the scene entering reference Auto. Both share the same rendering stages. The skin verdict reverses, so matching the digital stages alone cannot select the physical target.

On the KAF Auto comparison, removing H improved mean colour error on all seven other models and worsened mean skin error on six. It helped both metrics in all 70 blackbody tests on those models. It worsened skin in 600 of 959 LED tests. For the main hypotheses, daylight skin error rose from 4.10 to 7.50 while LED skin error fell from 4.64 to 4.26.

**Test Kelvin and tint directly.** We paired each of 80 LEDs below 3500 K with a blackbody within 1.1 K, then also created a smooth positive spectrum matching the LED's full observer XYZ to within 1e−12 on the model grid. These smooth controls are constructed spectra. Matching XYZ permits different camera channel responses to coloured surfaces.

| KAF target, seven other models, 560 comparisons | LED skin on → off | XYZ-matched smooth skin on → off | H removal helped smooth and hurt LED | Reverse |
|---|---:|---:|---:|---:|
| Neutral lock | 1.80 → 2.84 | 3.57 → 1.24 | 477 | 0 |
| Projected Auto | 4.86 → 6.95 | 4.73 → 2.96 | 348 | 12 |

The reversal survives a neutral lock, so a Kelvin threshold or a change to Auto cannot resolve every case. On the main hypotheses with Auto the direction was often opposite, with 5 of 400 helping smooth only and 99 helping LED only. With the matrix target and Auto the seven models improved on average under both sources. These results argue against switching H by source type.

## Independent sensor calibration

[Two-reference test](h_cal.py) · [Results](evidence/h_cal.csv) · [Previous unlabelled test](DAY.md)

The fit here uses no H, flash, camera names, saved history or Adobe profiles. We simulated exact neutral measurements with separate red and blue divisors of 0.74 and 0.86, and checked the same relative errors with unity divisors. For each light we predict the native neutral from independently supplied XYZ and the two interpolated native matrices, then divide the measured ratios by the prediction. We combine two estimates by their geometric mean per channel. A second control supplies the full source spectrum to two smooth response estimates built from the native matrices.

| Pair of independently specified lights | Both within 3%, XYZ | Both within 3%, spectrum |
|---|---:|---:|
| Warm blackbody and daylight | 2,226 / 2,232 | 2,232 / 2,232 |
| Warm LED and daylight | 3,444 / 29,760 | 16,046 / 29,760 |
| Warm LED and cool LED | 352 / 15,360 | 4,404 / 15,360 |

All pairings of six warm blackbodies, 80 warm LEDs, 31 daylights and 16 cool LEDs are reused across 12 responses. Warm means below 3500 K, cool and daylight span 5000–7000 K. These correlated, noise-free trials give the solver information unavailable from ordinary photos. The 3% tolerance is an experimental comparison. With XYZ, both LED estimates agreed within a ratio of 1.03 on both channels in 2,199 cases. In 2,195 of those, at least one combined divisor still missed the tolerance. A second similar LED can repeat the same bias. The next independent check should use measured broad sources and reserve LEDs for testing. Ordinary shooting can remain flash-free.

## Reproduce

Run from this directory with assertions enabled. The public aggregate check uses NumPy. Numerical replay uses the [existing private replay inputs](FIX.md#reproduce), [gain archive and spectra](DAY.md#reproduce) and verified host firmware setup. No photos, calibration logs, individual identifiers or firmware are included. The scripts verify the stored results by default. To regenerate, append the option `--write` and a separate output directory.

```bash
python check_h.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
lights=(--spectra "$SPECTRA" --lights "$LIGHTS")
python h_cal.py "${lights[@]}"
python h_test.py "${lights[@]}" --gain-archive "$GAIN" --firmware "$FW"
python h_light.py "${lights[@]}" --gain-archive "$GAIN" --firmware "$FW"
python h_raw.py --archive "$AUTO" --skin-archive "$SKIN" --replay "$REPLAY" --firmware "$FW" --raw "$ORIGINALS" "$CARDSET"
```
