# M9 Auto white balance research

**19 December 2026 · Research only · No change to the app**

Can each physical RAW camera supply a better input to the M9 no-flash estimator without an Adobe profile, a phone-specific fit or a fixed warmth adjustment? Native calibration estimates part of the relative gain. The result depends on the starting neutral, the scene and how we model the M9.

## Resume here

Read [the relative white balance experiment](RELATIVE.md) first. Keep the remaining historical chart correction and current Auto path provisionally. The new estimator and changes to gain placement are offline experiments.

- All seven lamp captures recorded Android Auto. Deliberately applying Sunlight made the greys much yellower. Balancing from a candidate grey removed most of the yellow on grey, yet dropping the correction still shifted all three lamp skin regions towards yellow.
- Mean relative gain error fell on the 23-light comparison and rose on the older 2,310-scene set. Even with the exact simulated gain, removing the correction helped skin on the seven other models and hurt it on the main calibration.
- [Measure the physical M9 change](RELATIVE.md#next-physical-comparison) between a measured neutral and Auto alongside two phone sensors. Keep the scene selector separate from forced firmware Auto. No images, logs or firmware are needed for the public checks.

Run from the repository root with Python 3.10+ and NumPy.

```shell
python research/m9-native-auto/check_relative.py
python research/m9-native-auto/check_chart.py
python research/m9-native-auto/check_isolation.py
python research/m9-native-auto/check.py
```

[Relative replay](RELATIVE.md#reproduce) · [Chart correction](CHART.md) · [White and colour comparison](ISOLATION.md) · [Gain study](TRANSFER.md) · [Earlier replay](REPLAY.md) · [Prior evidence](BACKGROUND.md)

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
