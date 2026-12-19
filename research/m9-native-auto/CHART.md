# Does the improved M9 conversion still need the old tungsten chart correction?

19 December 2026 · M9 Standard sRGB · Offline research · [Resume the project](README.md)

**Keep the remaining correction for now.** Removing it improved the average error of ten test colours on every other sensor model in the main Auto comparison. It also made every measured phone skin region yellower. Six of seven other models had a higher mean skin error with Auto. A few fluorescent lights drove the average. We have evidence that the old correction offsets some white-balance errors, but no evidence that the M9 firmware requires this particular matrix.

No application, APK, camera defaults, saturation, Tungsten Guard or manual white modes changed. No Adobe profile or device-specific switch was added.

## What changed in the test

The [4.16 switch](../../patches/datasheetcolour416/README.md) changed the sensor model and the chart correction together. The [4.28 change](../../patches/lookfixed428/README.md) made that combination permanent. The correction H was fitted against 11 usable colours in one tungsten review JPEG. That experiment used Medium High saturation on the app side. It provides limited evidence for carrying H over to another conversion and saturation setting. The [earlier white test](ISOLATION.md#is-the-renderer-compensating-for-a-bias) compared two Auto projections through the old conversion.

Here the RAW input, Auto decision, inverse, gain, exposure and rendering settings are identical within each on/off pair. B is the white-normalised Kodak conversion. F is the experimental four-light fit. The exact change in the improved conversion is

| Test | Correction retained | Correction removed |
|---|---|---|
| Earlier conversion | H B | B |
| Improved conversion | (2 F + H B) / 3 | (2 F + B) / 3 |

For a linear input x, removing H changes the output by `(I − H) B x / 3`. The difference is independent of F before the nonlinear stages. Both sides map equal channels to equal channels. A grey under Auto can have unequal channels because the chosen white differs from the scene white.

## Measured phone samples

The replay used 20 archived RAW grids with one effective camera calibration. These are paired changes in appearance. No matched physical M9 image establishes an absolute skin error. The seven grey regions are candidates, and the three lamp skin regions include hand and forearm samples. Several views repeat the same scene.

The first comparison freezes the actual 4.63 scene selector's white and substitutes the improved conversion on both sides. That selector gave the firmware estimator zero weight in these scenes. The separate lamp adjustment can still operate with Tungsten Guard off. The trial uses the 3.5° shadow maximum with Oranges enabled. All entries are means over frames.

| Region | Retained | Removed | Paired change | Moved towards yellow |
|---|---:|---:|---:|---:|
| Lamp skin hue | 53.66° | 55.61° | +1.95° | 3/3 |
| Other skin hue | 63.60° | 66.15° | +2.56° | 8/8 |
| Candidate grey b* | +14.03 | +14.89 | +0.86 | 7/7 |

With both warm adjustments disabled the skin changes were +1.96° and +2.61°. With the 7° maximum and Oranges enabled they were +1.99° and +2.50°. Forcing the original firmware estimator with the archived history instead of the selector gave +2.31° on lamp skin and +2.63° elsewhere at 3.5°. All of these tests kept exposure fixed.

**Why yellow?** H adds red and green into blue. Its blue row is [0.076008, 0.107168, 0.816824]. On a warm surface, removing the row can reduce blue. Swapping the three rows in all six orders gives mean contributions of +0.60° from red, −1.28° from green and +2.63° from blue for the +1.95° lamp shift. Keeping only the blue correction raised both mean skin and chart errors on the other models under Auto.

**Full-resolution cross-check.** We rechecked the earlier 4.15 webcam-card DNG replay, including its four exact conversion matrices and the decoded 4096 × 3072 JPEG patch measurements. With the same Auto white, light grey b* rose from +9.37 to +9.77. Choosing the white from that patch gave +0.65 on both sides. The other four greys' mean chroma was 4.08 → 4.23 with Auto and 0.504 → 0.504 with card white. The two printed warm patches still shifted +2.32° and +1.98° with card white. The card has no certified values and its printed colours are separate from human skin.

[Phone regions and row contributions](evidence/chart_regions.csv) · [Card replay](evidence/chart_card.csv) · [Code](chart_regions.py)

## Same surfaces and lights across sensors

Smaller numbers mean closer agreement with the simulated M9. Each entry is the mean of individual distances in the CIELAB a*, b* plane after 8-bit Standard sRGB rendering. Lightness is excluded. The main comparison uses 0.5× exposure and disables both app hue adjustments. All arrows show retained → removed.

| White treatment and sensor group | Skin | Ten test colours | Grey |
|---|---:|---:|---:|
| Supplied neutral, five assumptions for the primary calibration | 1.62 → 2.25 | 4.65 → 3.99 | 0 → 0 |
| Supplied neutral, seven other models | 1.98 → 1.70 | 3.26 → 2.52 | 0 → 0 |
| Original no-flash Auto, primary | 8.64 → 8.82 | 8.53 → 8.17 | 8.22 → 8.37 |
| Original no-flash Auto, seven other models | 7.25 → 7.41 | 6.54 → 6.17 | 6.56 → 6.78 |
| Revised colour into Auto only, primary | 7.64 → 8.12 | 7.62 → 7.19 | 6.98 → 7.12 |
| Revised colour into Auto only, seven other models | 6.94 → 7.01 | 6.31 → 5.88 | 6.18 → 6.31 |

Each row averages 23 lights per model, excluding A, D65, LED-B1 and LED-B5. The simulated Auto path is forced for this table. The primary group represents uncertainty about one real calibration. The other models use published response curves and synthetic camera matrices. They are simulations, with no claim about the JPEG output of physical handsets.

| Other sensor model, original Auto | Skin | Test colours | Grey |
|---|---:|---:|---:|
| Galaxy S20 | 8.06 → 8.42 | 7.08 → 6.92 | 7.35 → 7.53 |
| Galaxy S7 Edge | 6.41 → 6.46 | 6.17 → 5.70 | 5.85 → 5.92 |
| Galaxy S9 | 7.99 → 8.37 | 7.00 → 6.82 | 7.34 → 7.73 |
| iPhone 10 | 7.00 → 7.02 | 6.52 → 6.02 | 6.62 → 6.85 |
| iPhone 11 | 7.03 → 7.00 | 6.28 → 5.82 | 5.99 → 6.11 |
| iPhone 12 Pro Max | 6.84 → 6.90 | 6.24 → 5.79 | 5.95 → 6.46 |
| iPhone 8 | 7.44 → 7.66 | 6.48 → 6.16 | 6.79 → 6.89 |

**How often did it help?** Of 161 other-model and light pairs, 96 improved on both skin and colours, two improved on skin only, 13 improved on colours only and 50 worsened on both. Median skin error change was −0.43, while the mean was +0.15. The three largest mean skin losses occurred under fluorescent illuminants FL4, FL6 and FL12. Across these, removing H added 2.81 on average. Across the remaining 20 lights it reduced error by 0.25. These three were identified after scoring. All 23 remain in the reported result.

Under the tungsten reference A, removal reduced Auto skin error from 2.94 to 1.65 on the seven models and from 2.66 to 1.97 on the primary group. A is a fit light. These numbers cannot justify a tungsten-specific rule. In the primary group with a supplied neutral under A, the direction reverses from 1.08 to 1.96.

**Which colours?** Patches 7, 11 and 12 (orange, yellow green and orange yellow) accounted for essentially all the net improvement on the other models. Patches 5, 6 and 9 got worse. Under D55, signed skin b* error moved from −2.72 to −1.42. Under FL4 it moved from +8.95 to +12.27. The yellowward movement helps when the initial result lacks yellow and hurts when it already has too much.

[Summary](evidence/chart_summary.csv) · [Per model and light](evidence/chart_detail.csv) · [Joint outcomes](evidence/chart_joint.csv) · [Individual colours](evidence/chart_patches.csv) · [Code](chart_test.py)

## Which part of white balance matters?

FL6 produced the largest skin loss among the other models. The projected phone grids and virtual M9 disagreed on 77.74% of classifications, including rejected blocks. None had zero total weight. The mean final position was (295, 232.7) against (201, 133). Turning H off happens downstream of this error.

The controls below use the same mixed scenes and reference output. Let P map phone RAW to the estimated M9 sensor, n be the starting phone neutral, w be green-normalised P n, u be the reference M9 starting white and t its final Auto white. The final three controls deliberately use information supplied by the simulation.

| Control on the seven other models | FL6 skin | All 23 skin | All 23 colours | All 23 grey |
|---|---:|---:|---:|---:|
| Original Auto | 30.62 → 33.47 | 7.25 → 7.41 | 6.54 → 6.17 | 6.56 → 6.78 |
| Supply t to the original inverse | 9.40 → 10.33 | 5.68 → 6.09 | 5.53 → 5.05 | 5.20 → 5.42 |
| Supply w × t / u to the original inverse | 1.40 → 1.60 | 2.61 → 1.96 | 3.44 → 2.72 | 1.36 → 0.99 |
| Convert at n and apply u / t afterwards | 1.67 → 1.16 | 1.97 → 1.69 | 3.16 → 2.47 | 0 → 0 |

**The starting white and the change in white both matter.** In the third row the inverse receives the reference change expressed around the projected starting white. That removes the starting offset from the request. On the primary group this same control still raised mean skin error from 1.93 to 2.21 with H removed. Neither the reference white nor the reference ratio is available to the phone. Substituting the phone's own estimated gain after conversion raised the other models' mean skin error to 8.63 → 8.45, above the original Auto pair. The two operations should stay separate in the next investigation.

Holding the rendered flat grey exactly fixed by rescaling the off matrix's rows changed the other models' skin comparison to 7.25 → 7.19 and colours to 6.54 → 6.03. On the primary group skin still went from 8.64 to 8.69. Substituting the reported phone neutral in the same control left a +0.84 b* change in seven real candidate greys. The phone neutral does not reliably identify a scene grey.

[Endpoint and ratio checks](evidence/chart_endpoints.csv) · [Code](chart_endpoints.py)

## Boundaries of the result

- **Sensor calibration.** The primary calculation uses the archived ForwardMatrix, Bradford adaptation and Kodak matrices. The same smooth four-light fit is shared across five response assumptions. For each other sensor we computed its own F from simulated paired measurements. The published curves lack handset ForwardMatrix data. B therefore uses an interpolated Kodak matrix times the inverse interpolated native colour matrix, balanced at the chosen white. On the primary group this approximation preserved the direction of all three Auto changes. Using the earlier balanced M9 projection as the alternative base on the seven models nearly eliminated the chart benefit (6.263 → 6.272). Do not assume that every real phone would benefit.
- **Metadata-only variant.** Predicting the eight training responses from the native camera matrices and common observer XYZ, with the same Kodak target, gives 7.265 → 7.292 on skin and 6.732 → 6.176 on colours for the other models. It needs no measured sensor curve for fitting. It still assumes a shared target and training palette.
- **Targets.** The main model combines [the digitised KAF-18500 response](../../docs/notes/M9_SENSOR_KAF18500_NOTES.md) with the M9 matrix white. The fit and scoring models share this target. Switching the target to the M9 matrix for colour as well as white reverses the other models' Auto skin result to 8.19 → 7.81. The earlier five-surface palette uses this alternate target. Its 2,310 scenes gave 9.82 → 8.40 on colour, with 1,993 improvements. Excluding the two overlapping fit lights gave 9.92 → 8.46 across 2,170 scenes. These are correlated model comparisons.
- **Exposure and strength.** At 0.25×, 0.5× and 1× scoring exposure the other models' Auto skin changes were +0.008, +0.152 and +0.363. Halving H's remaining effect at 0.5× gave +0.047 on skin, −0.270 on colours and +0.079 on grey. The same signs held for the primary group. No tested strength is an established general optimum.
- **Sample selection.** Each 600-block mixed scene has 270 neutral blocks, 180 skin spectra and 150 repetitions of patches 3–12. Scoring uses 960 separate skin spectra, the mean over patches 3–12 and a 20% grey. F uses patches 13–18 and 1–2. The ten scored colours are held out from F but visible to Auto in the main test. They can overlap earlier matrix fits. H originally used a different review comparison. Replacing the scene's colours with 13–18 keeps all scored colours hidden from Auto and gives 6.59 → 7.17 skin and 6.52 → 6.17 chart for the other models. Skin spectra count measurements, with no guarantee of distinct people.

[Older palette results](evidence/chart_palette.csv) · [Code](chart_palette.py)

## Resume here

Keep both versions available in the offline replay. The next useful test is to measure how accurately the phone can recover the M9's **change** from its starting white with the same physical light and surfaces. Use a measured neutral alongside skin, orange, green and cyan under daylight, tungsten and a fluorescent or narrow-band LED. Record the active selector, starting white, class counts, final white and applied gains. Pair phone RAW with M9 measured-white and Auto DNG plus Standard sRGB JPEGs. Repeat on a second physical sensor before choosing a default. Do not tune a light threshold from these simulations.

## Reproduce

Start in `research/m9-native-auto`. With Python 3.10+ run `python check_chart.py` for the published arithmetic, including reconstruction of the main means from model, light and patch groups. The complete numerical replay uses NumPy, openpyxl, the [same numeric inputs](ISOLATION.md#numeric-inputs-for-the-common-comparison) and the owner's [local archives](private-archives.sha256). Use the verified local 1.216 image for the Standard matrices and tone curve. The scripts compare against the checked-in CSVs by default. Use `--write /separate/directory` to regenerate results.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
FW=/path/to/m9-1_216.decrypted.upd
GAIN=/path/to/M9_Gain_Order_Tests
AUTO=/path/to/M9_Native_Auto_Tests
SPECTRA=/path/to/numeric-inputs
CARD=/path/to/M9_463_Replay
python check_chart.py
python chart_test.py --firmware "$FW" --gain-archive "$GAIN" --spectra "$SPECTRA"
python chart_endpoints.py --firmware "$FW" --gain-archive "$GAIN" --spectra "$SPECTRA"
python chart_palette.py --firmware "$FW" --gain-archive "$GAIN" --spectra "$SPECTRA"
python "$CARD/check.py"
python chart_regions.py --firmware "$FW" --archive "$AUTO" --card "$CARD"
```

The card archive's independent check needs Pillow. The other phone replay uses exposure-scaled Bayer means and an existing tile selection. It scores the median tile after linear-light averaging in each tile, then averages across frames. For skin the shift is wrapped hue in degrees. For other regions it is b*. These numerical samples omit spatial processing and JPEG encoding. The card table comes from the earlier full JPEG replay. The GitHub results contain aggregate measurements only.

In the tables, `improved` is the primary paired comparison. `old` uses B without F, `half` removes half of the remaining H contribution, and `fitOnly` replaces the entire blend with F. `drop` and `keep` isolate the indicated rows. `inputOnly` changes the balanced colour projection into Auto and preserves the original inverse. `both` also changes the inverse. The profile and gain controls reuse fixed Auto decisions within each comparison. Endpoint-table positions and mismatches always describe the initial decision against the reference, even when the calculation substitutes another white.
