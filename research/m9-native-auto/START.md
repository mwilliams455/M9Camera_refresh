# Recovering the starting white without calibration history

19 December 2026 · [Research index](README.md) · [Previous relative gain tests](RELATIVE.md)

**A single RAW frame and its native calibration can improve the estimate substantially.** The same frame cannot always tell us whether a tint belongs to the light, the subject or the camera. The clearest finding is that even a good phone neutral can become very yellow when mapped into the virtual M9. There is also a separate, smaller shift from removing the chart correction.

**Decision.** Keep the current app unchanged. Test the new white projection separately from chart removal and integer chroma rounding. The results below use the existing project interpretation of M9 1.216 no-flash Auto and Standard sRGB. The no-flash estimator is forced for diagnosis. The [archived scene selector](RELATIVE.md#did-sunlight-cause-the-lamp-result) gave it zero weight on this set. No phone profile, camera name, stored white observations, extra warmth or chart term enters the new white estimate.

## Two whites to recover

1. **Scene neutral on the phone.** What would an evenly reflecting surface measure on the active RAW stream? Its current reported neutral is a prior. Native matrices alone carry no information about the current lighting.
2. **Starting white in the virtual M9.** What R/G and B/G should the M9 see before Auto decides how much warmth to retain? A conversion that maps the phone's whole tint into this white can change which firmware zones receive the blocks.

The method called `broad` in [the code](start_white.py) takes the median green-normalised ratios of unsaturated, sufficiently bright RAW blocks close to the reported white. It requires support over a range of brightnesses, some other colours in the scene, and agreement in tint under the native matrices. Otherwise it keeps the reported white. The test uses the same rule on every sensor. The thresholds are exploratory and were chosen after inspecting the indoor set.

For the direct projection P, use the interpolated virtual M9 matrix times the inverse effective phone matrix. The effective A/D65 matrices include CameraCalibration and AnalogBalance once. The `nearest` alternative generates candidate sensor neutrals from a blackbody curve with a gradual daylight tint allowance. It picks the nearest pair of log R/G and B/G ratios to the estimated scene neutral s. For the chosen temperature T and native prediction z, the new projection is

```
Q = M9(T) × inverse(phone(T)) × diag(z / s)
```

Normalise Q to preserve the original projected green at s. Project all blocks using Q, run the same Auto decision and limit, then invert Q to return to the phone. This treats the deviation from the assumed curve as calibration error for one frame. It can remove a genuine lamp tint. The `fixedK` control retains the native estimate of temperature and changes tint alone. Neither procedure uses calibration history.

## What happened on the original phone files?

The [RAW check](start_raw.py) matched the seven original lamp DNGs and single webcam card DNG by digest. It rebuilt all eight 30 × 20 grids to within 10⁻¹² and checked the stored measurement tiles. For the primary check it discarded every block touching the chosen grey or skin regions from both the neutral search and Auto. The same surfaces can extend outside the masks. The lamp greys were originally chosen from dominant brighter colours. These are unverified reference surfaces. The card has no certified values.

In the seven lamp frames the reported neutral averaged 3,910 K under the native matrices and the sampled greys averaged 3,471 K. Their average absolute tint difference was only 0.00087 Duv. The actual room temperature remains unknown.

| Seven lamp frames with regions withheld | Mean ratio discrepancy to grey | Mean grey b* after Auto | Three skin regions, mean hue |
|---|---:|---:|---:|
| Reported neutral, direct projection | 20.10% | +16.96 | 62.38° |
| New neutral, direct projection | 5.37% | +14.45 | 60.38° |
| Reported neutral, nearest projection | 20.10% | +2.26 | 43.39° |
| New neutral, nearest projection | 5.37% | +0.45 | 38.85° |
| New neutral, temperature held fixed | 5.37% | −1.50 | 34.63° |

The new neutral changed six of seven inputs. The source discrepancy is calculated before Auto. It is the mean of `100 × (exp(max(abs(log(estimate / reference)))) − 1)` over the two ratios. Higher CIELAB b* means yellower. The light-grey card patch still reached **+8.82** after the nearest projection. With that patch excluded from the search, the estimated white disagreed with it by 7.35%. All phone samples share one calibration signature.

[Rebuilt RAW and withheld results](evidence/start_withheld.csv) · [Full grid results](evidence/start_phone.csv) · [Source ratios](evidence/start_source.csv)

### Where did the yellow originate?

For this intervention the sampled grey itself supplies s and all the original blocks enter Auto. It deliberately gives the estimator extra information.

| Change from direct projection | Mean lamp grey b* | Skin hue |
|---|---:|---:|
| Use s directly for white balance, bypass Auto | +0.13 | 42.56° |
| Use s to start direct Auto | +14.06 | 60.30° |
| Change only the projected starting white | −0.41 | 39.41° |
| Change only the balanced colour response | +14.33 | 61.04° |
| Change white, colour response and inverse | −0.16 | 39.08° |

The limit was inactive on all seven direct estimates. Replacing all scene colours with the sampled grey while preserving each block's green level still produced +19.90 b*. The wrong projected white is sufficient to reproduce the cast in this test.

The card behaves differently. With its sampled patch as the source and the nearest projection, its b* went from +0.64 immediately before the limit to +8.55 afterwards. Some warmth is therefore introduced by the limit in this particular replay. Its correct amount on a physical M9 is unresolved.

In [the eight combinations](evidence/start_path.csv), bits 1, 2 and 4 select the alternative starting white, balanced colour response and inverse respectively. The requested gain is expressed around the inverse's own starting white. [Code](start_isolate.py)

## Why skin still moves with white balance locked

At the sampled neutral and original exposure, removing the remaining one-third [historical chart term](CHART.md#what-changed-in-the-test) moved all three hand and forearm samples towards yellow, averaging **+2.26°**. The change was +2.12° at −1 stop and +2.60° at +1 stop. Tungsten Guard, Golden Browns and Oranges were off.

| Output row changed | Linear channel change | Contribution to hue change |
|---|---:|---:|
| Red | −0.57% | +0.67° |
| Green | −0.40% | −1.25° |
| Blue | −1.49% | +2.84° |

Contributions average all six row replacement orders. The matrix difference before the firmware curve is `(I − H) B x / 3`, where B is the balanced Kodak conversion and H the historical correction. On these samples the blue reduction splits into −1.09 percentage points from the red–blue difference and −0.41 from green–blue, with rounding. These differences vanish on perfectly equal channels. No sampled skin value clipped at the linear input or switched Standard matrix branches with white fixed to the grey.

[Row effects](evidence/start_skin.csv) · [Linear changes](evidence/start_linear.csv) · [Division, matrix selection and H](evidence/start_factor.csv)

### A separate integer colour effect

A second check uses individual 2 × 2 Bayer superpixels and horizontal pairs from the three original skin regions. The [native pair arithmetic](../../payload/app/src/main/cpp/m9color_jni.cpp) reproduced the numerical replay on all 331,776 tested pairs across the three exposures and both chart choices. This verifies the arithmetic in the checked-in source. The test omits full demosaicing, spatial noise processing and JPEG encoding.

At the original exposure with H retained, mean hue was 34.42° at the Standard RGB output, 40.62° after the current paired YCbCr path, and 36.37° if only the two chroma values were rounded to nearest before conversion back to RGB. The last comparison isolates **4.25°**. The chart-removal shift persisted at +2.24° with the current arithmetic and +2.21° with rounding. These absolute hues use different spatial sampling from the tile table above. Low chroma makes degrees sensitive to small numeric changes. This does not establish how a physical M9 should round.

[Paired results](evidence/start_pairs.csv) · [C++ comparison](start_cpp.py)

## Cross-sensor checks

The [23-light comparison](RELATIVE.md#cross-sensor-results) uses five response assumptions for one main-camera calibration and seven published sensor models with synthetic matrices. All 23 lights are outside the four fit lights. These tests simulate a virtual M9. No physical handset comparison or reference M9 portrait is available.

When the source neutral was exact, the new projection lowered the mean virtual starting-white error from 9.34% to 6.01% on the main calibration and 7.00% to 4.81% on the other models. Relative gain error fell from 10.59% to 6.26% and 9.55% to 4.21% respectively. Most of the improvement came from fluorescent and LED scenes. On the older 2,310 layouts the mean projected gain error with the exact source changed only from 8.71% to 8.67% and the median worsened from 4.65% to 5.48%.

| Mean skin error, lower is closer | Main calibration, H on → off | Other models, H on → off |
|---|---:|---:|
| Original direct Auto | 8.64 → 8.82 | 7.25 → 7.41 |
| Nearest projection, improved colour fit | 6.00 → 5.63 | 4.61 → 4.18 |
| Nearest projection, native matrix fit | 6.84 → 6.37 | 5.11 → 4.52 |
| Exact neutral on both sides, Auto bypassed, improved fit | 1.62 → 2.25 | 1.98 → 1.70 |

Scores are mean distances in the CIELAB a*, b* plane across 960 test skin spectra per model and light, at 0.5× exposure. The improved colour fit uses simulated sensor responses and the main calibration's existing fit. The native alternative predicts fit inputs from the native colour matrices. Both share the Kodak target and score against its colour response combined with the M9 matrix white. See [the fit definitions](CHART.md).

**Why the answer about H changed.** On the main calibration the nearest projection leaves a mean skin b* residual of −3.78 against this model. Removing H adds yellow and takes it to −2.55. When both sides use the correct neutral without Auto, the same removal moves +0.11 to +1.45. It can compensate for an Auto error in one setting and create a colour error in another. The improved-fit LED subset of the other models still worsened from 4.18 to 4.41. Using the digitised sensor response for the reference white as well as colour also reverses both overall skin results. Keep H available as an independent test factor.

[Virtual results](evidence/start_virtual.csv) · [Fit and reference sensitivity](evidence/start_native.csv) · [Earlier layouts](evidence/start_palette.csv)

### Failure cases

- On the earlier layouts a deliberate −0.15, +0.15 log offset in reported R/G and B/G raised the source error to 16.18%. The broad search reduced this to 5.34% across all 2,310 cases. It made two harmful changes in 231 scenes containing no neutral patches.
- With a correct starting white the broad rule made eight false changes in 276 skin-only scenes, and 17 in 3,312 two-material scenes. The stricter `diverse` rule avoided those eight skin errors, but changed only three of the seven lamp estimates with measurement areas withheld. It also failed in two-material scenes.
- The same-tint test can reject a real tint correction. With a ±0.05 common log offset on both channels, source error stayed at 5.13% on the balanced 23-light set. The projection's colour prior cannot tell genuine off-curve lighting from phone calibration bias.
- The paired ambiguity control supplies exactly the same readings and metadata twice. The first interpretation is a tinted surface and the second a neutral under different lighting. It is an algebraic sensor-space test. It demonstrates why a measurement or an additional assumption is needed.

[Public scene controls](evidence/start_control.csv) · [Single- and two-material tests](evidence/start_stress.csv)

## How to resume

For a physical comparison pair measured white and Auto on a real M9 with the same neutral and skin under tungsten, warm LED and daylight. Record the RAW and selector decision on at least two phone modules under each light. Compare the virtual starting white before looking at the final JPEG. Hold the measured neutral fixed to compare H and rounding independently. Avoid fitting the projection to the webcam card.

### Reproduce

Run in `research/m9-native-auto` with Python 3.10+ and NumPy. The first three commands after setup require only the repository. The public checker verifies the aggregate arithmetic and prior baselines across 2,615 rows in 13 new tables.

```shell
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python check_start.py
python start_control.py
python start_palette.py
```

Full replay uses the existing [private archive list](private-archives.sha256), [numeric inputs](ISOLATION.md#numeric-inputs-for-the-common-comparison) and openpyxl. The optional original-file check also uses SciPy, the original seven lamp and one card DNGs, and a C++17 compiler for `--cpp`. Omit that flag to skip the compiled arithmetic check. The scripts compare with the published CSVs by default. To regenerate results add `--write /separate/directory` to a numerical test.

```shell
AUTO=/path/to/M9_Native_Auto_Tests
GAIN=/path/to/M9_Gain_Order_Tests
SKIN=/path/to/M9_Skin_Channel_Tests
FW=/path/to/m9-1_216.decrypted.upd
SPECTRA=/path/to/numeric-inputs
python start_control.py --spectra "$SPECTRA"
python start_phone.py --archive "$AUTO" --firmware "$FW"
python start_isolate.py --archive "$AUTO" --firmware "$FW"
python start_raw.py --archive "$AUTO" --firmware "$FW" --skin-archive "$SKIN" --raw /path/to/lamps /path/to/card.dng --cpp
for test in start_virtual.py start_native.py
do
    python "$test" --gain-archive "$GAIN" --firmware "$FW" --spectra "$SPECTRA"
done
```

The numerical tests preserve the reported neutral if the candidate differs by less than 10⁻¹² in every channel. This prevents a mathematical no-op from moving a repeated grey across an integer decision boundary. Empty, fully dark and clipped source grids have explicit fallback checks. Original data, firmware, masks and logs remain private.
