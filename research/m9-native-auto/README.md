# M9 Auto white balance research

**19 December 2026 · Research only · No change to the app**

**The previous blue response gave a warm LED template too much weight under simulated tungsten.** Both native matrices help correct it. The latest correction stayed inactive on all 16 real files. Keep it in diagnostics.

## Resume here

Start with [the tungsten results and next test](WARM.md). The new experiment changes the colour transform with white balance frozen. Production, including its historical chart correction H, is unchanged.

- At 2350, 2500 and 2700 K the two-matrix reconstruction with a bounded blue adjustment reduced mean skin error from 1.74 to 0.84 across seven comparison models. All 21 cases also improved on the other colours relative to the same reconstruction with the previous lighting model. A second set improved skin in 27 of 28 cases below 2856 K.
- A different spectrum producing the same RAW white worsened skin on all seven models. The original phone greys also depart substantially from the predicted curve. Check the relative scale of red and blue versus green on real streams before relaxing the rejection rule.
- [Blue response at fixed white](BLUE.md) isolates the blue contribution and the earlier phone hue changes. [Firmware packing](ROUND.md) verifies the arithmetic. [Starting white](START.md) separates scene estimation and the projection into the virtual M9.

Run from the repository root with Python 3.10+ and NumPy.

```shell
python research/m9-native-auto/check_warm.py
python research/m9-native-auto/check_blue.py
python research/m9-native-auto/check_round.py
python research/m9-native-auto/check_start.py
python research/m9-native-auto/check_relative.py
python research/m9-native-auto/check_chart.py
python research/m9-native-auto/check_isolation.py
python research/m9-native-auto/check.py
```

[Tungsten replay](WARM.md#reproduce) · [Blue response replay](BLUE.md#decision-and-reproduction) · [Firmware packing replay](ROUND.md#reproduce) · [Starting white replay](START.md#reproduce) · [Relative gains](RELATIVE.md) · [Chart correction](CHART.md) · [White and colour comparison](ISOLATION.md) · [Gain study](TRANSFER.md) · [Earlier replay](REPLAY.md) · [Prior evidence](BACKGROUND.md)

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
