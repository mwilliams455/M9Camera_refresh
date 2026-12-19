# Can M9 Auto learn sensor calibration from daylight and LEDs?

19 December 2026 · [Research index](README.md) · [Previous flash and ambient study](FLASH.md)

**Use the illumination estimate as a diagnostic. Do not let it set permanent red and blue gains.** A batch of neutral-rich RAW scenes often separated daylight from the particular commercial LEDs we tested. Yet an unlabelled fit recovered both channel factors within 3% only 7 times in 72 attempts. Assuming the typical daylight photo was D65 worked on one group of dates and failed on warmer daylight. In the phone replay the forced split raised M9 limit hits from two lamp greys to all seven.

Normal photography can stay single-frame and flash off. This branch contains research only. We used the project's reconstructed M9 1.216 no-flash Auto and Standard sRGB path. We omitted the historical chart multiplier H, Tungsten Guard, extra warmth, hue offsets and Adobe profiles. We retained the [existing downstream conversion](STABLE.md#controlled-transfer-to-other-sensors), including its shared reflectance samples and nominal Kodak response. No device name or saved correction enters the solver. No app settings, firmware, APK or production code changed.

## What happens to the phone pictures?

We used [the earlier archive split](TWIN.md#reproduce). Matching the native matrix signature and metadata precision gave 62 additional Bayer files across four streams, disjoint by RAW payload from 20 earlier files. We did not use a phone white, scene label, camera name or JPEG as a calibration reference. The metadata precision check selects the same study cohort. It is never a light detector.

We black-subtracted and applied the DNG shading maps, pooled the two greens and screened a 30 × 20 RAW grid. We required at least 60 blocks between 1% and 80% in all channels, both on the full grid and after leaving each quadrant out. We sampled up to 144 eligible blocks per view. 58 files were usable. On the main stream, 51 of 55 qualified across 19 dates. Only 35 kept the same joint decision across all five views. The joint detector voted daylight for 40, the colour-spread detector for 23 and the nearest native white for 11. These are votes. The archive has no independent illumination labels.

No usable file passed the joint 0.8 vote plus support check. The stricter test also required five consistent qualifying views, less than or equal to 0.03 log spread in both divisors and an in-range estimate. None of nine pooled fits passed the stability checks. All three median-daylight variants also failed. **Every non-unity result below was deliberately forced** to measure the cost of trusting it. There was no automatic change.

[Phone counts](evidence/day_phone.csv) · [Batch fits](evidence/day_fits.csv) · [Median daylight fits](evidence/day_prior.csv)

### Separate replay on 16 earlier main-camera RAW files

We froze each fit before replay. The scored regions were masked from the estimator. We used the prior broad starting white, nearest native projection and the firmware-derived Auto decision, including its limit. The phone's original reported neutral still enters the downstream light lookup as in the [prior experiment](TWIN.md). The reference here has no extra channel correction and no H.

| Forced estimate | R and B divisors | Mean b* on 7 lamp greys | Mean absolute b* | Limit hits | Hue on 3 lamp skin regions | Hue on 2 window skin regions |
|---|---|---:|---:|---:|---:|---:|
| No adjustment | 1 / 1 | +0.56 | 1.17 | 2 | 38.14° | 63.55° |
| Median of joint daylight estimates by date | 0.6568 / 0.8560 | +10.40 | 10.40 | 7 | 48.49° | 64.66° |
| Fit to 31 supported frames across 13 dates | 0.7061 / 0.8763 | +8.30 | 8.30 | 7 | 47.70° | 65.10° |
| Same fit, common scale only | 0.7866 / 0.7866 | +0.15 | 1.22 | 2 | 37.39° | 65.03° |
| Treat median detected daylight as D65 | 0.6744 / 0.9272 | +12.73 | 12.73 | 7 | 49.21° | 63.56° |

Positive b* points toward yellow. The skin hues describe movement around the CIELAB a*, b* plane. No matched physical M9 JPEG or known correct skin hue was available. The change in absolute b* is a diagnostic of neutrality. A physical M9 may deliberately retain warmth. The lamp, window and other regions can overlap by frame. The held-out uncertified webcam card's light patch moved from +10.01 to +20.51 b* with the supported fit. It supplied no target values.

### Why the large yellow change?

The supported solution changes the input R/B ratio by a factor of 0.8763 / 0.7061, or about **+24.1%**. Using only the geometric mean preserves R/B. Corrected RAW and final white use the same divisors, so their division cancels the direct gain. The white projection, Auto decisions and colour matrix lookups can still change.

| Stage | Mean grey b*, off → split | Lamp skin hue, off → split | Change in lamp skin hue |
|---|---:|---:|---:|
| Keep original final WB and update colour conversion | +0.56 → +0.56 | 38.14° → 38.01° | −0.13° |
| Re-estimate white before the M9 limit | −0.36 → +2.16 | 37.50° → 42.71° | +5.20° |
| Apply the full M9 Auto decision | +0.56 → +8.30 | 38.14° → 47.70° | +9.55° |

The split changed 19.33% of the block decisions on the lamp-grey frames. The yellow shift starts before limiting. The limit adds 6.14 b* to the split result versus 0.92 b* to the baseline. Mean shifts use the unrounded values. A blanket skin adjustment, a warmer lamp rule or relaxing the firmware limit would obscure the effect of the starting white.

[Replay code](day_raw.py) · [Region results](evidence/day_raw.csv) · [Packing checks](evidence/day_packing.csv) on 10,592,256 evaluated region pixels, counting repeats, with zero RGB mismatches in either comparison.

## How we tested identification separately from calibration

For each effective native A and D65 matrix pair we computed two smooth nonnegative approximations to spectral sensitivity using the [existing solver](blue_native.py). The effective matrix is analogue balance × camera calibration × colour matrix where those terms exist. We used D65 then A internally. The two matrices constrain a response but do not measure its full spectral shape.

For a neutral surface, normalise RGB by green. For channel c in {R,B}, the measured ratio equals the underlying sensor ratio under that light multiplied by a channel factor d[c]. A change of light or a change of d can move the same ratio. We estimate d as measured over expected. We divide by it before projecting to the M9. The reported factors are divisors in the sensor basis, never proposed JPEG gains.

We tested **12 response models**. Five plausible responses share one main-stream calibration. Seven use published phone sensitivities and simulated matrix pairs. The twelve models represent eight distinct matrix pairs. Only the archive replay used physical phone captures. The main sensitivity curves are hypotheses. We reused the earlier unequal stress case d = (0.74, 1, 0.86) and a clean control (1, 1, 1). The unequal case is a deliberate simulation. The phone's true divisors remain unknown. Success requires both estimated divisors to be within 3% relative error. This is an engineering tolerance for comparison.

### One frame at a time

[Detector](day_native.py) · [Simulation](day_trials.py) · [Classification counts](evidence/day_class.csv) · [Factor errors](evidence/day_error.csv)

We estimated white from a dense region of log R/G and log B/G. Centre on the medians, use 0.06 bins, then average log ratios within 0.05 per axis of the peak. The shape features are seven quantiles on eight axes relative to this white, support and RMS spread. A global diagonal gain translates log colours while preserving these relative features for a fixed block set. A dominant coloured object can win the peak. Real noise, clipping and block selection may change it.

Per calibration we trained 48-tree ExtraTrees models on 2,400 simulated scenes with independent log offsets in ±0.36, five standard daylight spectra and mixtures of nine standard LED spectra. The classifier variants use white alone, shape alone, or both together. A nearest-white baseline uses the same reference lights. A separate regressor, trained only on daylight, predicts the expected daylight white. No test spectra, calibration history or surface labels enter inference.

The main test lights were **44 measured outdoor spectra** and **137 commercial LED spectra**. We also tested daylight through one glass transmission curve, 39 fluorescent spectra and equal observer-Y mixtures of daylight and LED. The test uses six material draws per model and light, 144 tiles per draw. Varied scenes have 45 neutral tiles and 99 material draws. Portraits have 36 neutrals, 90 held-out skin draws and 18 other materials. We separately stressed a dominant colour and a grey-only surface. These deliberately favourable scenes have many neutral samples. The counts reuse lights, sensors and materials and do not represent independent photographs or field prevalence.

The table pools varied scenes and portraits equally under the unequal stress case. Each entry is the percentage called daylight. A high first column and a low second column are desirable.

| Joint detector at 0.5 | Actual daylight called daylight | LED called daylight | Balanced accuracy |
|---|---:|---:|---:|
| All measured sources | 67.4% | 15.8% | 75.8% |
| Both sources restricted to 5,000–7,000 K | 66.7% | 44.7% | 61.0% |
| Same sensor white by construction | 76.7% | 73.5% | 51.6% |

The middle row uses a common band, with different distributions within it. Under the same band the joint detector called 99.7% of daylight portraits and 50.4% of LED portraits daylight. On matched whites shape alone reached 68.1% balanced accuracy, with only 50.6% daylight recall. The joint detector called 96.3% of matched LED portraits daylight. The larger response to portrait composition undermines a general scene rule.

For the exact-white test we mixed three nonnegative commercial LED spectra inside their sensor-white convex hull. We matched both R/G and B/G to better than 1e−10 on the actual simulated response, preserving the materials and noise draws. Only 206 daylight/model combinations lay in that hull. **202 were comparison models and four were main variants.** This is an adversarial test with limited main coverage. It is not an LED prevalence estimate.

Requiring a joint vote of at least 0.8, 20% cluster support and 0.06 log RMS rejected all ordinary commercial LEDs in the pooled unequal test. It admitted only 1,751 of 6,336 daylight scenes, all portraits. Just 696 of those 1,751 produced both correct factors. It also accepted 258 mixed and 233 fluorescent scenes. The joint detector's high votes therefore give weak evidence for a channel correction.

### Multiple scenes on the same sensor

[Fit and evaluation](day_align.py) · [Results](evidence/day_align.csv) · [Median daylight test](day_centre.py) · [Sensitivity results](evidence/day_centre.csv)

Fit one translation in log R/G and log B/G to many estimated whites, with no source labels. Search ±0.36 in 0.012 steps. Score the distance to the closest native prediction across five daylight and nine LED references with a Gaussian width of 0.035. Average by occasion and give each occasion equal weight. The initial stability check requires six occasions, score ≥0.5, no boundary hit, span ≤0.06 among solutions within 0.02 of the best score, and leave-one-out movement ≤0.036. This is a heuristic. The archive's 31 supported frames scored 0.4825. A width of 0.06 raised the score but reached the boundary.

We split outdoor spectra by date, 19 on ten dates for fitting and 25 on nine other dates for evaluation. We split LEDs separately, 68 and 69. Each of six draws per model gets twelve outdoor plus twelve LED scenes in an unlabelled pool. The simulator treats each as a separate visit. The algorithm has no required proportion of each source. Fit and evaluation use disjoint skin sets. A nearest-reference decision after the fit is a separate classifier from the single-frame trees.

| Unequal channel stress | Held-out daylight recognised | Held-out LEDs called daylight | Both factors within 3% | Mean absolute R / B errors |
|---|---:|---:|---:|---:|
| Five main variants | 100% | 0.97% | 0/30 | 4.30% / 6.05% |
| Seven comparison models | 100% | 2.90% | 7/42 | 2.60% / 4.15% |

On the held-out LED subset at 5,000–7,000 K, false daylight rose to 2.78% and 12.90% respectively. About 61% and 65% of the equal mixtures were called daylight. Clean sensors exposed the danger. The unguarded algorithm changed 71/72 clean fits and pushed 65 outside tolerance. The stability check accepted changes on 22 clean fits and still left 20/72 clean cases outside tolerance. On unequal inputs it accepted 32 fits with only five successes. Neither method should learn silently from a photo roll.

### Can we assume the middle daylight photo is D65?

We classified the pool with the fit above, then divided the per-channel median in log space for detected daylight by the native D65 prediction. This adds an assumption about the photographer's typical light. The experiment uses independent visits with a fixed noise realisation during the gain sweep. Each row below uses the unequal channel stress.

| Batch composition with 12 additional commercial LEDs | Successful median fits out of 72 attempts | Guard accepts | Wrong accepted fits |
|---|---:|---:|---:|
| First set of daylight dates | 72 | 70 | 0 |
| Other dates and other LEDs | 59 | 51 | 8 |
| First set with simulated glazing | 44 | 50 | 14 |
| Warmer standard daylight mixtures from D50 to D60 | 0 | 71 | 71 |
| Daylight mixed equally with LEDs | 0 | 6 | 6 |
| LEDs only | 0 | 0 | 0 |

The median requires at least six daylight visits. The guard also requires six other visits, an interior initial solution, an in-range median, leave-one-out movement ≤0.03, median maximum deviation ≤0.06 and ≥90% label agreement after recentering. The warmer batch failed even on a clean sensor, with 71 wrong accepted fits. Common and reversed injected offsets are in the same table of evidence. Consistency across days can reflect consistently warm light. The first set of dates contained many spectra near D65, so the first row alone overstates transferability.

## What additional information would make this work?

[Reference experiment](day_reference.py) · [Reference results](evidence/day_reference.csv) · [Single-frame controls](evidence/day_error.csv)

Forcing the class to daylight on all 4,464 actual daylight cases within 5,000–7,000 K still gave just 1,283 successful joint estimates (28.7%). The shape-only estimator got 1,562 (35.0%). Giving the joint experiment the actual light spectrum while retaining the RAW white estimate raised success to 4,448 (99.6%). Supplying both the spectrum and the true neutral reached 4,464.

A separate noise draw tested how much reference detail is needed. It holds the RAW tiles fixed across these alternatives, uses 31 outdoor and 16 commercial LED spectra in that band and evaluates the same 12 response models. The other reference tests supply information independent of the photo. The daylight approximation interpolates the two neighbouring standards in reciprocal temperature, clamped to D50–D75.

| Supplied information | Both factors within 3%, daylight | Both factors within 3%, LEDs |
|---|---:|---:|
| Assume D65 on every frame | 73.3% | 0.5% |
| Correct CCT, use a daylight spectrum | 98.3% | 0% |
| Correct light XYZ, interpolate native matrices directly | 98.6% | 0.1% |
| Correct spectrum, native response estimates | 99.7% | 24.5% |

With actual daylight, entering 200 K too low or too high yielded 64.6% or 93.7%. At 500 K too low or too high, only 0% or 2.3% succeeded. This is a sensitivity test. It cannot establish whether the earlier room estimate was off by 500 K. The independent CCT here comes from the simulated input's spectrum. The same phone's AWB estimate cannot be assumed to provide that reference.

On LEDs even the correct spectrum leaves uncertainty in the reconstructed sensor response. The smooth native fits do not fully constrain how real channels see narrow peaks. The tests cover one commercial database and a small daylight-colour subset. They cannot establish a rule for all LED technologies.

### Exact ambiguity with coloured scenes

[Construction](day_ambiguity.py) · [Bounds](evidence/day_ambiguity.csv)

We paired each outdoor and commercial LED spectrum within 50 K of each other in the common band. For each of 18 pairs and each model, allow the LED case a different unknown diagonal and scalar exposure so the neutral matches the clean daylight case. Hold the native matrices fixed. The [existing smooth overlap construction](chroma_overlap.py) produces 26 bounded, non-grey reflectances per pair whose three RAW channels coincide under both hypotheses. Both sides see the same reflectances. The maximum absolute normalised signal difference was below 1e−12.

If one channel's two possible divisors are 1 and d, the best possible worst-case relative error is |d − 1| / (d + 1). In 190/216 constructed cases at least one channel exceeded the 3% bound, including 90/90 main-variant cases. Both channels exceeded it in 149/216. No deterministic estimator using just those identical noiseless RGBs and matrices can always solve both cases. These are designed counterexamples. They measure neither frequency in everyday photos nor the value of an independent sensor, temporal variation or a known reference.

## Transfer to M9 rendering across sensors

[Replay](day_virtual.py) · [Results by lighting family](evidence/day_virtual.csv)

Each balanced unlabelled fit was frozen before scoring [43 different spectra](stable_inputs.py). The six draws reuse test scenes. The virtual test supplies exact test neutrals to separate calibration error from scene-white selection. We compare with the prior nominal Kodak model and projected M9 reference white, using the same no-flash estimator. Scores are mean distances in the CIELAB a*, b* plane on 960 separate skin reflectances and ten other colours at 0.5× exposure. Lower is closer to the model. These are not physical M9 measurements.

| Channel truth and method | Main variants, skin / colours | Comparison models, skin / colours |
|---|---:|---:|
| Unequal, no adjustment | 7.88 / 7.99 | 7.69 / 6.97 |
| Unequal, forced pooled fit | 6.95 / 7.15 | 6.11 / 5.60 |
| Unequal, stability check | 7.68 / 7.81 | 6.64 / 6.07 |
| Unequal, correct divisors | 6.49 / 6.86 | 5.62 / 5.29 |
| Clean, no adjustment | 6.49 / 6.86 | 5.62 / 5.29 |
| Clean, forced pooled fit | 6.98 / 7.17 | 6.09 / 5.59 |

An intentionally large starting bias leaves room for improvement even with inaccurate gains. On the main models, the forced fit improved mean warm-light skin error from 5.78 to 5.25, but mixed-light skin error rose from 5.05 to 6.37. The effect can reverse on clean sensors. This comparison does not establish that production H is necessary or that it can safely be removed.

## Decision and next experiment

Keep any source classification diagnostic. Leave the current production path unchanged. Do not substitute a fixed D65 assumption, a global amber correction or a skin-only hue shift. Preserve the M9 limit and ordinary flash-off shooting.

The most informative next measurement is one setup session per physical RAW stream. Use the same diffuse spectrally neutral surface under independently measured broad daylight and a second broad source, with two unsaturated exposures per source. Record a reference at the surface, the original RAW and the physical calibration metadata. Estimate R and B independently without fitting any M9 appearance. Freeze only if reproducible across sources and exposures, then test under an unseen LED and mixed light with the no-adjustment and historical baselines. A matched physical M9 capture is needed to settle intended warmth.

For an automatic veto, record the optional [Camera2 scene flicker result](https://developer.android.com/reference/android/hardware/camera2/CaptureResult#STATISTICS_SCENE_FLICKER) with independently labelled frames. Frequency is only a clue to modulated light. An anti-banding setting is not a measurement. Missing or negative flicker evidence cannot certify daylight. This signal was not used to obtain the scores above.

## Reproduce

Run from this folder. [Public checks](check_day.py) require Python 3.10+ and NumPy. They verify 777 aggregate rows, earlier replay controls and 200 random invariance trials. The numerical studies used Python 3.12, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0 and openpyxl 3.1.5. See [the previous input layout](TWIN.md#reproduce) for the spectral, archive and firmware variables. Private photos, logs and firmware stay outside GitHub.

Use a separate LIGHTS directory, with the files directly inside it. The [input reader](day_inputs.py) checks hashes.

- Priji Balakrishnan, *Measuring and Modelling Equatorial Light*, PhD dissertation, Singapore University of Technology and Design, 2019. [Equatorial skies dataset](https://github.com/prijibalakrishnan/equatorialskies/tree/c21b4fbabb2b0e6d72366b15c1520d1d5367ed44/datasets). Use all 44 files ending in K.csv. These are horizontal daylight measurements from four Singapore sites, spanning 19 dates. UK conditions may differ.
- IES TM-30-15 data via [LuxPy](https://ksmet1977.github.io/luxpy/build/html/spectrum.html). From [spds](https://github.com/ksmet1977/luxpy/tree/9c5daf1873868950534ec29126601a36732e9107/luxpy/data/spds) use IESTM30_15_Sinfo.txt and IESTM30_15_Sspds.dat. From [rfls](https://github.com/ksmet1977/luxpy/tree/9c5daf1873868950534ec29126601a36732e9107/luxpy/data/rfls) use IESTM30_15_R99_5nm.dat and GlassSpecTrans_indoor_illuminants.csv. We filtered the Commercial category by LED or Fluorescent prefix. Both outdoor and commercial lights use 380–740 nm over the same 1 nm samples, projected to linear 10 nm basis weights. The room glazing test uses one example curve.
- [Earlier spectral inputs](SCALE.md#reproduce) and [published phone response sources](evidence/sources.csv). For CCT we used the existing observer and [locus approximation](method.py) over the same model grid. Values above its 20,000 K ceiling are clipped for temperature reporting. They remain outside the 5,000–7,000 K subset.

The scripts compare with the stored data by default. Add `--write /separate/directory` to produce fresh tables.

```bash
python check_day.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
lights=(--spectra "$SPECTRA" --lights "$LIGHTS")
for part in trials align centre ambiguity reference
do
    python "day_${part}.py" "${lights[@]}"
done
python day_virtual.py "${lights[@]}" --gain-archive "$GAIN" --firmware "$FW"
study=(--spectra "$SPECTRA" --logs "$LOGS" "$EXTRA" "$PAIRED"
       --pool "$POOL1" "$POOL2" "$POOL3" "$POOL4" --raw "$ORIGINALS" "$CARDSET")
python day_phone.py "${study[@]}"
python day_raw.py "${study[@]}" --archive "$AUTO" --skin-archive "$SKIN" --replay "$REPLAY" --firmware "$FW"
```
