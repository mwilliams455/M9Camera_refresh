# M9 Auto white balance research

**19 December 2026 · Research branch · 4.66 device results**

**[Read the 4.66 field test first](FIELD466.md).** All 18 same-RAW comparisons were usable. Projected M9 Auto went too blue on the paper and doorway in mixed light. Keep the chart correction for now. Test full, half and zero additional lamp warmth, and check outdoor exposure and shadow rendering separately. The device trial covers one camera and has no skin or physical M9 reference.

## Resume here

[4.66 one-RAW comparison](https://github.com/mwilliams455/M9Camera_refresh/tree/claude/m9-compare466/patches/m9compare466) tests A versus B for white balance and B versus C for the chart correction. Keep the original filenames. A fallback set can test the chart correction only.

[Several unknown lights and one outlier](LOCUS.md) improved calibration in controlled simulations. All four phone fits failed on the archive and shifted the seven lamp greys towards yellow. The independent channel adjustment remains off.

[What validation would justify removing the historical chart correction?](VALIDATION.md) The same RAW comparison moved all 11 skin regions towards yellow at three exposures. Simulated LEDs and smooth sources can give opposite answers at matched white. Keep H for now and test it separately from the independent red and blue calibration.

Start with [the comparison against 4.63](FIX.md). Compare the existing lamp path, lamp warmth removed and projected M9 Auto at fixed colour. Keep the experimental native conversion separate. That earlier study was a desktop replay.

- [Daylight and LED classification](DAY.md) separated many sources, yet only 7 of 72 unlabelled fits recovered both sensor factors within 3%. Keep illumination detection diagnostic.

- [Flash pairs and flash-free calibration](FLASH.md) compared an optional setup pair with ambient references. No verified physical flash pair was available.

- [The two-white search](TWIN.md) recovered both factors within 3% in 142 of 144 simulations containing A and D65. Only 14 of 144 passed when both lights were absent. Forcing the proposed split moved all seven lamp greys into the M9 limit.

- [The multi-light study](STABLE.md) tests 176 camera records, 16 separate RAW files and 12 sensor models. Only two streams had substantial warm and cool coverage.

- [The matrix and RAW scene study](CHROMA.md) covers 92 device-mode transforms, ten paired DNGs and equal-RAW counterexamples.
- [The 21% discrepancy](SCALE.md) traces the main stream's white ratios before rendering. All 82 initial main-camera logs fell below 90% of the smooth-light prediction. Seven telephoto logs from two other calibrations did not. The lamps and scenes are uncontrolled.
- Under a simulated continuous lamp and a fluorescent light the same sensor can report identical whites yet need opposite decisions about correction. A single neutral under an independently known source helped in simulation. Test a second source before assuming a constant per-stream scale.
- [Tungsten response](WARM.md) explains why previous LED weighting overcorrected blue. [Blue response at fixed white](BLUE.md) isolates the channel movement. [Firmware packing](ROUND.md) verifies the arithmetic. [Starting white](START.md) separates scene estimation and projection.
- No app default, build, firmware, sensor setting or historical chart correction changed.

Run from the repository root with Python 3.10+ and NumPy.

```shell
python research/m9-native-auto/check_fix.py
python research/m9-native-auto/check_day.py
python research/m9-native-auto/check_flash.py
python research/m9-native-auto/check_twin.py
python research/m9-native-auto/check_stable.py
python research/m9-native-auto/check_chroma.py
python research/m9-native-auto/check_scale.py
python research/m9-native-auto/check_warm.py
python research/m9-native-auto/check_blue.py
python research/m9-native-auto/check_round.py
python research/m9-native-auto/check_start.py
python research/m9-native-auto/check_relative.py
python research/m9-native-auto/check_chart.py
python research/m9-native-auto/check_isolation.py
python research/m9-native-auto/check.py
```

[Indoor rendering and Java checks](FIX.md#reproduce) · [Daylight and LED replay](DAY.md#reproduce) · [Flash and ambient replay](FLASH.md#reproduce) · [Two-reference replay](TWIN.md#reproduce) · [Multi-light replay](STABLE.md#reproduce) · [Transform and RAW replay](CHROMA.md#reproduce) · [Scale replay](SCALE.md#reproduce) · [Tungsten replay](WARM.md#reproduce) · [Blue response replay](BLUE.md#decision-and-reproduction) · [Firmware packing replay](ROUND.md#reproduce) · [Starting white replay](START.md#reproduce) · [Relative gains](RELATIVE.md) · [Chart correction](CHART.md) · [White and colour comparison](ISOLATION.md) · [Gain study](TRANSFER.md) · [Earlier replay](REPLAY.md) · [Prior evidence](BACKGROUND.md)

## Context and recovery

1. Read [the evidence and decision history](BACKGROUND.md) before changing the renderer. The M9 colour path remains Standard sRGB with Tungsten Guard off in the tests. The separate low-light lamp path can still add warmth.
2. Use the [native projection](native_cal.py), [temperature and tint solver](method.py) and [previous decision rules](guard.py) as the baseline. The project estimator is in [autowhite424](../../patches/autowhite424/) and the separate scene selector is in [scenewhite426](../../patches/scenewhite426/). This branch started at `f7ea2542fd0d627ddfcd8413d9aad38082434371`. The 4.64 study was an offline diagnostic against the 4.63 path. The branch does not install a 4.64 build.
3. For private replays, locate the owner's existing archives by filename in [the checksum list](private-archives.sha256). See [reproduction notes](BACKGROUND.md#private-replay). No original images, image grids, camera logs, capture identifiers or firmware are published here.

## Baseline results

Each simulated scene has 600 blocks. A disagreement includes one projection rejecting a block as dark or clipped. Lower percentages are better.

| Balanced scenes | Cases | Original | Always change | Stable majority only |
|---|---:|---:|---:|---:|
| Five response assumptions for one calibration × 23 lights | 115 | 34.39% | 28.16% | 32.14% |
| Seven other sensor models × 33 lights | 231 | 25.59% | 26.83% | 25.98% |

On D55 under the smooth response model, 270 greys move from class 6 to 8 and 41 yellows from outside the zones to 12. All 600 assignments then agree with the virtual reference. Auto moves from (268,235) to (287,252), one unit from (287,253). Under LED-V2, the stable rule breaks 270 classifications on each of three other models. A single mixture corrects 270. All of these are simulations. The 20 actual phone captures carry one effective calibration.

[Aggregate results](evidence/prior_scores.csv) · [Identical neutral example](evidence/same_white.csv) · [Sensor response sources](evidence/sources.csv)
