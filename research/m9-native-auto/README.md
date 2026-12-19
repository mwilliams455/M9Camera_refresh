# M9 Auto white balance research

**19 December 2026 · Research only · No change to the app**

**A sensor-derived blue row recovers part of the skin hue shift without the historical chart term.** Keep this in diagnostics. A warm-light regression on the peer models and the absence of a physical M9 reference remain open.

## Resume here

Read [the fixed-white blue response investigation](BLUE.md) first. No renderer, selector, APK or app default changed.

- With the final M9 Auto gains frozen, use the reported RAW neutral to select the blue-minus-green response. Holding red and green fixed reduced yellow in all 11 phone skin regions by 1.09° on average. The overall shift from dropping H had been 2.44°. Rebuilding red and green from native calibration as well moved only seven of 11 in that direction.
- Against the nominal target under 23 held-out lights, the blue-only correction lowered skin and colour errors in both model groups on average. Ten extra warm spectra exposed a peer regression. Compare the three [locked-white variants under matched lighting](BLUE.md#decision-and-reproduction) before changing production.
- The [firmware rounding study](ROUND.md) confirmed that the paired C++ arithmetic already matches the firmware. The [starting white investigation](START.md) explains the separate white projection.

Run from the repository root with Python 3.10+ and NumPy.

```shell
python research/m9-native-auto/check_blue.py
python research/m9-native-auto/check_round.py
python research/m9-native-auto/check_start.py
python research/m9-native-auto/check_relative.py
python research/m9-native-auto/check_chart.py
python research/m9-native-auto/check_isolation.py
python research/m9-native-auto/check.py
```

[Blue response replay](BLUE.md#decision-and-reproduction) · [Firmware packing replay](ROUND.md#reproduce) · [Starting white replay](START.md#reproduce) · [Relative gains](RELATIVE.md) · [Chart correction](CHART.md) · [White and colour comparison](ISOLATION.md) · [Gain study](TRANSFER.md) · [Earlier replay](REPLAY.md) · [Prior evidence](BACKGROUND.md)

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
