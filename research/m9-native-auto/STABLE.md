# Multi-light calibration and M9 Auto warmth

19 December 2026 · [Research index](README.md) · [Single-frame tests](CHROMA.md) · [The 21% discrepancy](SCALE.md)

**We can estimate a repeatable common scale for red and blue relative to green on the best-sampled stream. Its physical origin and the separate red and blue corrections remain uncertain.** The offline renderer can apply the estimate before the M9 no-flash decision and leave the final warmth to that decision. The tests do not establish a safe replacement for the production chart term.

The proposed calibration uses native A and D65 matrices and multiple neutral observations, with no chart-derived adjustment H, earlier fitted sensor profile, Adobe profile, camera identifier or JPEG feedback. Multiple observations are required for this experiment. No profile was installed, no new history is stored by the app, and no production or default setting changed.

## Evidence from the actual cameras

We paired 84 additional source-calibration and shading records and added them to the earlier set of 93 primary records, checked the physical camera, exposure, levels, identity and illuminants, and excluded one manual matrix capture. The 176 distinct device-mode captures group into seven signatures by the exact effective matrix pair. Two records with the same focal length can have different calibration. We never pool them by model name.

We counted a stream as sufficiently sampled for an exploratory fit with at least six capture dates and at least three dates in each of the warm and cool bands. These are study choices. The bands use model temperatures from the measured R/B ratio, below 3800 K and at or above 5500 K. There are no measured source temperatures. An occasion can contain multiple kinds of light.

| Stream | Records | Dates | Warm / cool dates | Fixed scale | Date bootstrap range |
|---|---:|---:|---:|---:|---:|
| 1, original main | 136 | 32 | 19 / 22 | 0.7801 | 0.7722–0.7861 |
| 2, second main calibration | 21 | 8 | 3 / 6 | 0.9125 | 0.8865–0.9452 |
| 3–7, five other calibrations | 19 total | 1–4 each | Insufficient | Withheld | — |

The range is the 2.5th to 97.5th percentile from 5,000 resamples of whole dates. It concerns sample mix only. Systematic errors in the phone white estimate, sensor model or assumed light spectra are outside this range.

### What the fit changes

The [model](stable_native.py) estimates a smooth sensor response from the active pair of native colour matrices, including CameraCalibration once. The [previous scale definition](SCALE.md#what-the-percentage-measures) matches log(R/B) to a continuous-light curve. The residual is the log of the geometric mean of observed R/G and B/G divided by that predicted at the same R/B. This is one observable.

- **Smooth** takes the median of each date's median residual and exponentiates it. Repeated shots on one date cannot dominate.
- **Fixed** first subtracts the predicted D65 departure from the smooth curve for this sensor, phased in between 4000 and 5000 K. This daylight assumption affects fitting only. One constant serves every test frame. On stream 1, the assumed D65 ratio is 0.9674 and this step changes the fit from 0.7589 to 0.7801.
- **Slope** fits the remaining residual against reciprocal temperature using median slopes between dates at least 50 reciprocal megakelvin apart. The prediction is bounded to the A–D65 temperature interval. On stream 1 it gives 0.7994 at 3000 K and 0.7718 at 6500 K.
- **Frame** assigns the whole smooth-curve discrepancy to calibration on each new frame. It is the earlier single-frame control.

For scale g the basis divisor is D = (g, 1, g). Divide the RAW grid, estimated scene white and calibration lookups by D consistently. Return the firmware white to the original basis once. At a locked final white f, (RAW / D) / (f / D) equals RAW / f. Applying 1/0.7801 to processed red and blue pixels would introduce a cast.

### Does the fit transfer?

The following percentages are mean absolute departures from the sensor's **daylight-adjusted light model** on held-out observations. They measure repeatability, with no independently measured spectral truth. Date tests omit all captures from one date at a time. The later test trains on the first half of dates and scores the second half. Band tests omit the entire band, possibly sharing dates. All methods see the same observations within a split.

| Test | Unity | Fixed | Slope |
|---|---:|---:|---:|
| Stream 1, held-out dates | 22.14% | 2.85% | 2.39% |
| Stream 1, later 58 records | 22.05% | 2.44% | 2.96% |
| Stream 1, warm band withheld | 19.87% | 3.51% | 3.41% |
| Stream 1, cool band withheld | 23.66% | 4.63% | 5.34% |
| Stream 2, held-out dates | 8.76% | 3.27% | 2.58% |

Stream 1's fixed coefficient remained between 0.7792 and 0.7810 across its 32 date folds. The slope did better on those folds, then worse on later captures and the withheld cool band. Stream 2 lost training coverage in three of eight date folds. Band holdouts intentionally break the coverage rule and are extrapolation tests.

[Calibration code](stable_logs.py) · [Stream counts](evidence/stable_logs.csv) · [Held-out results](evidence/stable_transfer.csv)

### Could the apparent shift be light?

For every white we intersected its R/B ray with the set of mixtures of plausible lights using two smooth response assumptions. We counted how many observations each scale can explain, giving each date equal weight. The base set contains 27 standard illuminants plus a 2000–10000 K blackbody grid. The expanded audit adds 43 challenge lights and never feeds back into the fit.

With 0.05 log tolerance, the expanded set explains **11.8%** of stream 1 at unity and **98.1%** at the fitted scale. Scales from **0.656 to 0.816** cover at least 90%. On stream 2, unity already explains **95.7%** and the 90% range is **0.744 to 1.029**. At the tighter 0.02 tolerance, unity covers 3.9% and 83.2% respectively. The evidence for applying a correction is much weaker on stream 2. These are conditional coverage fractions, without probabilities of a physical fault.

A second test allowed separate red and blue gains. We searched for a horizontal shift of log(R/B) on the predicted curve while refitting the common vertical shift. On stream 1, the best horizontal shift landed at the negative boundary for all three search widths, 0.15, 0.30 and 0.45. The implied red scale moved from 0.725 down to 0.626. This is an unstable basis for a temperature correction.

[Mixture audit](stable_support.py) · [Ranges](evidence/stable_support.csv) · [Separate-gain search](stable_axis.py) · [Boundary checks](evidence/stable_axis.csv)

## How much warmth did M9 Auto retain?

The profile was frozen before the [indoor replay](stable_raw.py). Exactly one signature matched the 16 original scored Bayer files. None of those 16 reported neutrals appeared in the calibration inputs. We checked DNG digests, regenerated the 30 × 20 grids, and withheld blocks that touched the measured areas from both the scene search and Auto. The scene white uses [the earlier broad search](START.md), with the reported neutral as a control.

This is the project's translation of the M9 1.216 no-flash estimator with the project reference module, followed by the firmware-derived Standard sRGB colour and paired chroma path. We forced Auto instead of the archived low-light selector. There is no extra amber adjustment, Tungsten Guard, optional hue rotation or historical chart correction. The H-free colour model still uses shared public reflectances and the nominal KAF response. The [earlier arithmetic checks](BACKGROUND.md) do not validate the physical module or the phone's estimate of it.

The nearest projection maps the calibrated starting white onto the model curve before Auto. The direct control passes residual tint through the matrix conversion. Both let the same estimator classify the blocks, apply brightness and area weights, and limit the final white. Nearest can suppress real lamp tint.

| Seven lamp grey regions | Mean g after adjustment | Signed b* | Mean absolute b* |
|---|---:|---:|---:|
| Nearest, no scale adjustment | 0.789 | +0.56 | 1.17 |
| Nearest, fixed | 1.011 | +0.07 | 1.36 |
| Nearest, slope | 0.989 | +0.06 | 1.10 |
| Nearest, frame | 0.992 | +0.09 | 1.19 |
| Direct, no scale adjustment | 0.789 | +15.59 | 15.59 |
| Direct, fixed | 1.011 | −1.46 | 1.77 |

With fixed calibration and nearest projection the individual greys ranged from −1.62 to +2.47 b*. The near-zero mean hides cancellation. Mean absolute distance from the model scale fell from 21.15% to 1.45%, but this alone did not improve absolute grey neutrality.

| Fixed scale, nearest projection | Scene white alone | Auto before final limit | Auto after limit |
|---|---:|---:|---:|
| Seven lamp greys, b* | +2.79 | −0.70 | +0.07 |
| Webcam card patch, b* | −3.87 | +0.50 | +10.09 |
| Three lamp skin regions, hue | 44.47° | 36.88° | 37.65° |
| Two window skin regions, hue | 59.69° | 65.11° | 65.11° |

The limit applied on two of seven lamp grey frames and on the card. This step added **9.59 b*** on the card and **0.77 b*** on average across the lamp greys. These are effects of changing the firmware decision with the downstream conversion recomputed. A constant added warmth would erase the distinction.

With the earlier nearest final white locked, changing only the calibration in the colour model moved lamp skin from 38.14° to 37.92° and window skin from 63.55° to 63.03°. Rerunning Auto gave 37.65° and 65.11°. Using only the phone-reported neutral as the starting estimate gave 41.50° on lamp skin. Neither the uncertified card nor the skin regions supply measured physical M9 colour truth.

[All regions and controls](evidence/stable_raw.csv) · [Packing agreement on 26,480,640 evaluated pixels](evidence/stable_packing.csv)

## Controlled transfer to other sensors

For each model we made 15 calibration observations under six continuous lamps, five daylight standards, two LEDs and two fluorescents. The fixed fit sees only the sensor's native matrices and the unlabelled whites. Warm and cool coverage passed on all models. We scored 43 different spectra, including mixtures, with 600 scene blocks and fixed brightness input 358. The five primary variants share one real calibration. Seven comparison models use published sensor responses and simulated native matrices. Neither group represents paired photographs of physical M9s.

We supplied exact sensor neutrals in this test. A nominal Kodak spectral response supplies balanced target colours. An M9 matrix white for the test spectrum supplies the starting white. Running the same no-flash estimator on the target grid gives the reference warmth. Scoring measures mean distance in the CIELAB a*, b* plane on 960 separate skin reflectances and ten other colours after Standard sRGB rendering at 0.5×. A lower number is closer to the model.

| Seven comparison models, 20% common deficit | Skin, locked white | Skin, Auto | Colours, Auto | Auto skin wins / 301 |
|---|---:|---:|---:|---:|
| Nearest, no adjustment | 1.585 | 5.803 | 5.473 | — |
| Nearest, fixed | 1.372 | 5.616 | 5.290 | 174 |
| Nearest, frame | 1.386 | 5.349 | 5.158 | 188 |
| Direct, no adjustment | 1.585 | 22.817 | 17.538 | — |
| Direct, fixed | 1.372 | 4.531 | 4.530 | 290 |

Wins compare against no adjustment with the same projection. The fixed fit recovered the common factor to 0.046% on average on the seven comparison models and 0.325% on the primary variants. On the primary variants direct fixed skin error was 6.749 and nearest fixed was 6.485. Correcting the scale does not determine the best projection. Frame fitting can also cancel errors in the simulated conversion.

With unequal factors of 0.74 on red and 0.86 on blue, the fixed common fit missed the worse channel by 8.02% on average on the peers. Nearest Auto skin error rose from 7.689 to 7.809. Two independent white measurements at known A and D65 spectra reduced that channel error to 0.037% and skin error to 5.614. Those lights are also native design anchors. A second test using 3200 K and D55 instead gave 0.198% channel error on peers and 0.531% on the primary variants. Misidentifying LED-B2 as A increased peer error to 3.41%.

In a separate stress test the common fit's peer scale error rose to 3.31% with a fluorescent-heavy calibration set and 7.04% with a persistent 7% neutral bias. We also tried accepting a profile only if it covered at least 90% of observations while unity covered less than 80%, with 0.05 log tolerance and adequate dates or simulated occasions. This post hoc filter would accept stream 1 and leave stream 2 unchanged. It also accepted unequal drift in every mixed-set model. It cannot establish the true channel split.

[Lighting sets](stable_inputs.py) · [Renderer trial](stable_virtual.py) · [Scores by family](evidence/stable_virtual.csv) · [Profile stress](stable_stress.py) · [Stress results](evidence/stable_stress.csv) · [Independent lights](evidence/stable_axis_test.csv)

## Decision and next measurement

Keep the code on the research branch. Retain the no-flash limit in the experiment. Avoid hard-coding either factor or adding amber from the card. The historical H and the production low-light selector remain unchanged. The experiment does not show that a neutral calibration reproduces the M9's full spectral response.

For each physical RAW stream, capture the same diffuse neutral under separately characterised warm and daylight sources, then hold out a third source such as a warm LED. Keep each original DNG and matching physical capture metadata. Include an exposure bracket to test scale stability. Fit the two ratios independently, then evaluate the third source with no refit. A physical M9 in the same light with the same skin and neutral targets is needed to validate intended warmth. If the measured ratios fail to transfer, keep the stream uncalibrated and investigate upstream white estimation or light-dependent response.

## Reproduce

Run from this folder. [Public checks](check_stable.py) use Python 3.10+ and NumPy. They reconcile 984 aggregate rows, earlier baselines and 200 invariance trials. Numerical replay uses SciPy, openpyxl, the [prior setup](ROUND.md#reproduce) and [previous spectral inputs](SCALE.md#reproduce). Use the 93 primary records from the [matrix study](CHROMA.md) and a separate folder containing the 84 additional paired SOURCECAL1A and RAWSHADING1A records. The original RAW inputs, capture identifiers, metadata and firmware remain private.

```sh
python check_stable.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for test in logs support axis
do
    python "stable_${test}.py" --spectra "$SPECTRA" --logs "$LOGS" "$EXTRA" "$PAIRED"
done
python stable_raw.py --spectra "$SPECTRA" --logs "$LOGS" "$EXTRA" "$PAIRED" --skin-archive "$SKIN" --archive "$AUTO" --replay "$REPLAY" --firmware "$FW" --raw "$ORIGINALS"
python stable_stress.py --spectra "$SPECTRA"
python stable_virtual.py --spectra "$SPECTRA" --gain-archive "$GAIN" --firmware "$FW"
```

Numerical scripts compare against saved tables by default. Add `--write /separate/directory` to produce fresh CSVs.
