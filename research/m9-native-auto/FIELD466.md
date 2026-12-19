# M9 4.66 field test

19 December 2026 · [Research index](README.md) · [Device comparison build](https://github.com/mwilliams455/M9Camera_refresh/tree/claude/m9-compare466/patches/m9compare466) · [Earlier lamp study](FIX.md)

**Keep the current chart correction and sRGB while testing a smaller change to the lamp path.** Full projected Auto went too blue in parts of the mixed-light room. At the window it worked better. Outdoor shadows also need separate exposure and tone tests. This research commit changes no app code.

## What the device saved

The 18 sets each have one 12 MP DNG and three sRGB JPEGs. A is the current renderer. B changes the starting white and uses the projected M9 Auto decision with the historical chart correction H. C uses B's white with H removed. All 18 comparisons scored successfully. B and C have identical neutral ratios within each set. All 18 logged pre-limit positions equal their post-limit positions. The DNG neutral matches A.

The data cover two indoor and 16 outdoor scenes on one main camera with one native matrix pair. Standard contrast, Standard saturation, Tungsten Guard off, 33% falloff, 7° Golden Browns and the Oranges look were held fixed. There are no skin samples, certified neutral patches or physical M9 reference images in this set. Nothing here identifies separate permanent red and blue corrections for a sensor.

| Scene | A to B, median ΔE76 | B to C, median ΔE76 | A lamp weight |
|---|---:|---:|---:|
| 01 · Toy car | 14.56 | 1.51 | 85.84% |
| 02 · Window flowers | 3.06 | 1.36 | 17.80% |
| 03–18 · Outdoor median | 0.92 | 1.30 | 0% in every shot |

I decoded the original JPEGs using their embedded matrix profiles and channel transfer functions to D50 Lab, with one-eighth JPEG decoding along both dimensions and matched orientation. I compared corresponding blocks with A lightness from 10 to 92. ΔE measures the change between renders. There is no reference error score. Aggregate outdoor results use equal weight per photograph.

[Pair measurements](evidence/field_pair.csv) · [JPEG method](field_measure.py) · [RAW checks](evidence/field_replay.csv)

## Mixed light and the extra lamp warmth

For scene 01 the A neutral R/G and B/G was approximately (0.463, 0.452). B started at (0.524, 0.399) and returned (0.595, 0.335). The red-to-blue gain ratio therefore fell by 42.36% before the colour matrix. The final position stayed at (168, 124) through the firmware-derived limit. The displacement happened earlier. The large change cannot be attributed to the historical chart matrix alone.

A blended lamp and phone estimates on both indoor captures with zero weight on the firmware result. The lamp path still applies its own warmth even with Tungsten Guard off. I kept A's blend weights, lamp estimate, phone estimate, H and look. I tested a multiplier of 0, 0.5 and 1 on the logarithm of the extra red and blue warmth ratios. The indoor samples below use b*, where negative is blue and positive is yellow. Values near zero on this one axis can still be shifted on the green–magenta axis.

| Surface | Saved A | Saved B | Saved C | Replay without extra warmth | Replay with half |
|---|---:|---:|---:|---:|---:|
| 01 · Door | +6.45 | −7.76 | −8.99 | −1.10 | +2.54 |
| 01 · Paper | +4.37 | −12.68 | −14.87 | −4.19 | +0.29 |
| 01 · Radiator | +11.35 | −1.28 | −1.34 | +5.34 | +8.31 |
| 02 · Sill | +3.09 | −0.67 | −0.80 | +1.05 | +2.06 |

The foreground and background favour different settings. The paper and floor are closer to b* zero at half warmth, whereas the radiator is closest in B. These are everyday objects under different lights. They give direction and sensitivity only. A change limited to the extra lamp warmth leaves all 16 outdoor frames alone by construction.

The stored RAW replay reproduced the final B source ratios within 0.48% on every frame. The maximum position difference was one unit per axis and the valid block count differed by at most one. On scene 01 I kept the starting white fixed. Masking 143 blocks covering much of the toy raised the red-to-blue gain ratio by 3.91% relative to the full replay. Omitting the 164 blocks originally assigned to estimator class 1 changed it by +26.6%. Classes 1 and 6 initially had similar populations of 164 and 156 but respective estimator weights of 87 and 29. This is a sensitivity check with the estimator recomputed after masking. It does not justify deleting a class or attributing the whole shift to the toy.

Replay uses adjacent Bayer samples, native calibration, the firmware-derived 1.216 Standard path, paired chroma and the app look. Across 42 observed region/variant combinations, the median absolute b* discrepancy was 0.33, with 37 below 1 and a worst result of 5.94 on the toy pillar. It omits the production demosaic, denoise and JPEG encoding. Agreement on the 1,487,360 sampled pre-JPEG colour and packing results checks that calculation only.

[Measured regions](evidence/field_indoor.csv) · [Controls](evidence/field_samples.csv) · [Mask tests](evidence/field_influence.csv) · [Packing](evidence/field_packing.csv) · [RAW method](field_raw.py)

## Outdoor colour and the separate stock camera

Removing H at locked white moved upper blue samples away from cyan by a median +6.40° in Lab hue and increased chroma by 1.28 C* across 16 frames. Lower greens shifted −2.06° towards yellow and gained 1.74 C* across ten eligible frames. The signs agreed in every eligible frame. These are colour and location filters with a minimum of 1,500 blocks. The per-frame median signed B to C lightness movement in the comparison mask was under 0.20 L* in magnitude throughout. H removal cannot explain the deep outdoor shadows. The [earlier skin results](VALIDATION.md) still apply.

Eight separately captured Xiaomi JPEGs matched scenes 11–18 in order by visual content and approximate time. Seven carried Display P3 profiles and one sRGB. Xiaomi had a higher median L* in all eight comparisons with A. The median of the differences was +11.3 L* in the upper band, +11.4 in the lower band and +16.3 overall. Bands cover 3–39%, 60–79% and 3–79% of height over the central 90% of width to avoid the watermark. Five of eight recorded lower nominal exposure using shutter time × ISO / aperture². Differences in timing, framing, exposure and processing prevent pixel-level claims or identification of the stock algorithm.

Limiting the seven P3 renders to the linear sRGB cube reduced their overall 90th-percentile chroma by a median 0.35 C*. Across all eight the median gap to C after limiting remained +17.34 C*. For upper blues I compared matching four-point lightness bins containing at least 100 blocks in each file. Xiaomi retained higher median chroma in every scene, with a median gap of +13.4 C* across the eight. That includes the sRGB reference. Gamut alone cannot account for the difference. The stock output is a comparison, with no claim that it matches Leica.

[Outdoor colour](evidence/field_colour.csv) · [Separate camera](evidence/field_stock.csv) · [Gamut controls](evidence/field_gamut.csv) · [Gamut method](field_gamut.py)

## Exposure and shadows

The reported capture ISO and shutter time matched their requested values in all 18 sets. Manual compensation was +1 EV on 11, +⅔ EV on 17 and +2⅔ EV on 18. The target energy ratios relative to the plan's reference are consistent with the user and automatic offsets on those three. The retired TC20 fields in the logs, including the gain columns in the pair export, are diagnostic. The actual effective render gain after representation scale was 1 throughout.

| Scene | Manual EV | RAW at white now | With +1 EV exposure | Lower L* replay | Lower L* with +1 EV gain |
|---|---:|---:|---:|---:|---:|
| 16 · Streetlight | 0 | 0% | 0.002% | 4.0 | 12.5 |
| 17 · Dark field | +⅔ | 0.26% | 5.43% | 2.0 | 5.9 |
| 18 · Backlit swing | +2⅔ | 5.87% | 10.28% | 7.3 | 19.7 |

The two experiments are independent. The exposure projection counts 2 × 2 Bayer blocks in which any channel reaches the DNG white level, before shading and white balance, assuming linear growth above the black level. It measures clipping risk, including single-channel clipping. The gain replay uses 432 small tiles per scene across the lower band. It holds A's white and colour fixed, then scales linear input before the tone curve without changing the RAW samples. Against the same locations in JPEG A, median absolute disagreement of the 16 baseline L* medians was 0.20 and the maximum was below 0.71. The replay preserves existing noise and clipping. It cannot predict the full result of a longer exposure.

[Exposure check](evidence/field_exposure.csv) · [Lower band](evidence/field_lower.csv) · [Exposure method](field_exposure.py) · [Replay method](field_lower.py)

## Next device experiment

1. Keep A, H, standard saturation and sRGB. Compare full, half and zero extra lamp warmth on each RAW with the same white sources and blend weights. Test a face beside a neutral patch under a single lamp, window light and mixed light. Keep the full projected decision in diagnostics so that the class mix can be studied separately.
2. Separate the outdoor metering test from shadow rendering. Compare the same bright sky and shaded foreground at fixed focus and exposure offsets while monitoring RAW headroom. For scenes like 18, evaluate tone placement at fixed exposure before adding exposure globally.
3. Keep sensor calibration independent. Repeat with a second physical sensor and a shared, independently measured reference. This set provides no new absolute calibration points.

## Reproduce

The public check uses only the standard library and the aggregate CSV files. Run it from this directory.

```sh
python check_field.py
```

For the optional private replay, use [the archive and firmware setup](BACKGROUND.md#private-replay) and point FIELD at the extracted 4.66 set in its original filename order. The eight independent reference frames were paired visually with the last eight device frames. Preserve that order. This reader expects the specific layout and profiles in the test set. Use trusted inputs only.

```bash
python field_measure.py "$FIELD" evidence
python field_gamut.py "$FIELD" evidence
python field_exposure.py "$FIELD" evidence
shared=(--folder "$FIELD" --out evidence --archive "$ARCHIVE" --firmware "$FW" --replay "$REPLAY")
python field_raw.py "${shared[@]}"
python field_lower.py "${shared[@]}"
```

The scripts check existing results by default. Use a separate output folder with `--write` to regenerate them. No photos, capture metadata files, image grids, firmware binaries or precise capture times are included here.
