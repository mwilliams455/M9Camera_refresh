# Can several unknown lights reveal both sensor offsets?

19 December 2026 · [Research index](README.md) · [Chart validation](VALIDATION.md) · [Earlier daylight and LED tests](DAY.md)

**Keep the independent red and blue adjustment off.** Fitting several different sources helped on simulated smooth lights. Trimming one outlier often identified a single warm LED. The fit still produced confidently wrong estimates on repetitive scenes. All four estimates from the main camera failed the checks and made the held-out lamp greys yellower when forced.

## Device test running separately

The [4.66 comparison branch](https://github.com/mwilliams455/M9Camera_refresh/tree/claude/m9-compare466/patches/m9compare466) tests a single-frame change. The [setup and output names](https://github.com/mwilliams455/M9Camera_refresh/blob/claude/m9-compare466/patches/m9compare466/README.md) are on the app branch. Use M9 colour, Auto white balance, flash off, single shot and RAW + JPEG. Start with Standard saturation and contrast and Tungsten Guard off.

- Compare A with B for white balance. A uses the current decision. B uses the broad starting white, native projection and reconstructed M9 Auto with its firmware limit where supported.
- Compare B with C for the historical chart matrix. They share the same white. C keeps the Kodak conversion and skips just the historical multiplier.
- If B and C say Fallback, both retain A’s white. Only the chart comparison is informative. The preview and single paired DNG keep the current path.

The portable sensor fit below is separate. The test app does not learn or apply these divisors. The firmware-derived Auto decision is never trained on the evaluation skin regions.

## What happened on the phone archive?

[Archive replay](locus_raw.py) · [Fit diagnostics](evidence/locus_fits.csv) · [Held-out measurements](evidence/locus_raw.csv) · [Packing checks](evidence/locus_packing.csv)

We used the same disjoint [archive split and preprocessing](DAY.md) as the daylight study. Of 62 matching RAW files on four physical streams, 55 came from the main stream and 51 supplied enough blocks. The other streams had at most four usable files each. The fitting set contained no independent light labels. One median log white per date gives each date equal weight. A date can contain several illuminants. The supported subset requires at least 20% support for the dense RAW cluster and at least 0.06 log colour spread.

We froze each estimate and deliberately tested it on 16 separate earlier main-stream RAWs. All four failed both loss and ambiguity checks. The table shows a forced diagnostic replay of the experimental native response without H, with projected M9 Auto, Standard packing and no flash. It does not predict the JPEG values of A, B or C.

| Fit | R / B divisors, green fixed | Mean b* on seven lamp greys | Limit hits | Lamp skin hue, three regions |
|---|---|---:|---:|---:|
| No additional adjustment | 1 / 1 | +0.56 | 2 | 38.14° |
| 51 files, 19 dates | 0.6403 / 0.8762 | +12.55 | 7 | 49.19° |
| Drop one date | 0.6309 / 0.9223 | +15.46 | 7 | 49.68° |
| 31 supported files, 13 dates | 0.6419 / 0.9066 | +13.92 | 7 | 49.42° |
| Supported, drop one date | 0.6561 / 0.9321 | +14.19 | 7 | 49.43° |

Positive CIELAB b* points towards yellow. The candidate greys and the webcam card are uncertified. Lamp skin samples are hands or forearms. These movement measurements cannot define a physical Leica M9 target. The best fit by loss still failed with 0.025 RMS and 0.123 log span. Its estimated divisors changed by at most 0.0253 log units when omitting one date. A stable estimate can still be biased. The independent colour packing cross-check recorded zero discrepancies across 2,206,720 pixels.

## Does a better starting white also rescue permanent calibration?

[Starting-white test](locus_field.py) · [Measured RAW ratios](evidence/locus_regions.csv) · [Pooled offsets](evidence/locus_starts.csv)

The 4.66 single-frame method compares candidate neutrals with the reported phone white and can retain the original estimate. The sensor calibration trial above uses the densest RAW colour cluster without that anchor. We tested both against the original seven candidate grey regions and the light patch on the webcam card. The error here is the larger absolute percentage difference in R/G or B/G relative to the measured patch. It is measured before JPEG processing.

| White | Within 3% on both channels, seven greys | With measured regions hidden | Full-grid median error | Worst error |
|---|---:|---:|---:|---:|
| Phone report | 0 | 0 | 19.90% | 24.68% |
| Dense RAW cluster | 2 | 2 | 3.08% | 8.89% |
| Broad starting white | 6 | 5 | 1.94% | 24.68% |
| Returned M9 Auto white | 4 | 5 | 2.99% | 6.90% |

The broad choice retained the phone white in the worst case. The Auto step reduced that error substantially. A near-neutral start and deliberate warmth at the output can coexist. On the separate webcam patch, broad started at +7.30% red and −5.16% blue. The full Auto result was −10.09% red and +10.58% blue. A webcam card with no reference values cannot establish how far an actual M9 would move the white.

We then substituted DNG AsShotNeutral, the broad estimate anchored on that tag, and just the 16 frames where it moved, into the 51-file calibration study. AsShotNeutral is an imperfect proxy for the camera report because the recorded profile and selected WB can matter. None of these six fits, with and without trimming, passed the loss check. The two supported-cluster controls reproduced the earlier values. Do not store per-frame white balance as a permanent correction.

### What to look for in the three files

The closest offline guide is the [full grid, app look, zero exposure offset](evidence/fix_raw.csv) using the [original replay](FIX.md). We selected current/current for A, forced/current for B and forced/removeH for C. For these scored frames the proposed white passed the validity check. These are region replays of archived decisions at matched settings. They are not photographs from the 4.66 device build.

| Measurement | A | B | C |
|---|---:|---:|---:|
| Mean grey chroma, seven indoor samples | 11.37 | 1.41 | 1.50 |
| Mean lamp skin hue, three samples | 49.90° | 35.40° | 42.30° |
| Mean window skin hue, two samples | 55.59° | 56.28° | 64.56° |
| Webcam light patch b* | +6.49 | +6.20 | +7.39 |

In this archive, look for lower grey cast from A to B and a move towards yellow in skin from B to C, even if the grey patches are close. Neither direction establishes the correct target. Use a same-light M9 reference where possible.

## Simulation with known shifts

[Solver](locus_fit.py) · [Evaluation](locus_test.py) · [Results by sensor group](evidence/locus_series.csv)

The solver receives unlabelled log R/G and B/G ratios. It uses two smooth estimates of spectral sensitivity from each native A and D65 matrix pair. There are no per-phone constants, saved divisors, Adobe profiles, flash pairs, reference cards or measured colour temperatures in the fit. It does assume both warm and daylight groups are present.

1. Simulate the sensor’s white under a 2,200–4,400 K blackbody locus and interpolated 5,000–7,500 K daylight. Sort observations by the difference of the two log ratios. The largest gap separates two candidate groups.
2. Fit one translation of the two curves to all samples. Search the log difference in steps of 0.002, solve the common log scale by least squares and penalise extrapolation. Use the resulting translation to derive separate red and blue divisors. The trimmed trial also evaluates each possible one-point deletion while keeping the original split fixed.
3. Test a provisional filter. Require at least two remaining samples per group, RMS at most 0.010 and a log span at most 0.06 in both fitted channels across candidates within 0.003 RMS of the minimum. These are diagnostic thresholds. They are not validated for deployment.

The set reuses the [source bank](VALIDATION.md) of six warm blackbodies, 31 measured daylight spectra, 80 warm LEDs and 16 cool LEDs. There are five hypotheses on one main calibration and seven peer responses from published curves with simulated calibration pairs. Each condition uses 12 deterministic draws on each model. The 144 correlated trials per cell are not 144 real cameras. The simulated divisors are 0.74 and 0.86, with green held at one. Each result was checked against unity divisors for translation invariance. This rescaling acts on noisy readings after exposure selection and cannot reproduce physical channel clipping.

With exact neutral observations in the smooth-source case, the number of trials recovering both divisors within 3% rose from 65 with one warm and one daylight sample to 102 with three of each and 100 with six of each. Repeating the same two lights six times stayed at 65. Light diversity helped more than the number of files.

The portrait simulation uses 144 surfaces per scene, including 36 neutral and 90 skin samples. The solver receives only the dense colour cluster from noisy RAW samples. It gets no surface labels. The table counts estimates within 3% on both channels with six warm and six cool observations. The last column counts how many trimmed estimates the provisional filter would accept, separated by accuracy.

| Portrait sources | Use all, out of 144 | Drop one, out of 144 | Accepted correct / wrong |
|---|---:|---:|---:|
| Different blackbodies and daylight | 102 | 113 | 1 / 0 |
| Repeat the same two lights | 62 | 63 | 11 / 15 |
| Replace one warm source with an LED | 11 | 94 | 2 / 3 |
| All warm sources are LEDs, plus daylight | 3 | 1 | 0 / 0 |
| Warm and cool LEDs | 0 | 0 | 0 / 0 |

The solver discarded the single warm LED in 136 of 144 portrait simulations. Both channels still met tolerance in only 94 trials, split between 54 of 60 main hypotheses and 40 of 84 peers. With a dominant non-neutral object, only one of 144 trimmed smooth-source trials met the target. Neither a low residual nor successful outlier removal proves the inferred divisors are right.

**Next test.** Keep the 4.66 comparisons independent of this calibration. Use fresh A/B/C sets under window daylight, a filament lamp and a warm LED on two physical modules. Check whether the same neutral target is actually represented by the dense RAW cluster in each scene. Evaluate stability within each light before pooling anything. For absolute sensor gain accuracy, reserve independently characterised broad-spectrum lights and targets. A matched Leica M9 exposure is the best test of intended warmth and skin colour.

## Reproduce

Use the [daylight inputs](DAY.md#reproduce) and the same shell variables, including the study argument array. The aggregate and translation checks need only NumPy and the published research scripts. Full replay also needs the private RAWs, logs and existing firmware host described there. Append an output directory with the write option to regenerate tables elsewhere.

```bash
python check_locus.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python locus_test.py --spectra "$SPECTRA" --lights "$LIGHTS"
python locus_field.py "${study[@]}" --archive "$AUTO" --skin-archive "$SKIN"
python locus_raw.py "${study[@]}" --archive "$AUTO" --skin-archive "$SKIN" --replay "$REPLAY" --firmware "$FW"
```
