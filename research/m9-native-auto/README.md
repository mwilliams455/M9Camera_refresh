# M9 Auto white balance research

**19 December 2026 · Research only · No change to the app**

Can each physical RAW camera supply a better input to the M9 no-flash white estimator, without an Adobe profile, a phone-specific fit or a fixed warmth adjustment? The two native reference illuminants fix one daylight failure. The change also causes errors under LEDs. Keep it diagnostic.

## Resume here

Read [the chart correction test](CHART.md) first. The improved four-light conversion still contains one third of the historical correction. We tested removing exactly that part, holding the white decision fixed.

- Keep the current default pending paired physical M9 measurements. Removing the correction shifted all 11 phone skin samples towards yellow. These are directional changes only.
- With the main simulated Auto path, removal improved mean chart error on all seven other sensor models. Mean skin error rose on six. Three fluorescent cases accounted for most of the loss.
- The [starting white and gain experiment](CHART.md#which-part-of-white-balance-matters) separates the reference Auto decision from the change relative to the starting white. Recovering that change from native inputs is the next question. Keep the physical selector separate from forced firmware Auto.

Run the public checks from the repository root. The first command needs only Python 3.10+. The others also need NumPy.

```shell
python research/m9-native-auto/check_chart.py
python research/m9-native-auto/check_isolation.py
python research/m9-native-auto/check.py
```

[Chart replay instructions](CHART.md#reproduce) · [Controlled white and colour comparison](ISOLATION.md) · [Gain study](TRANSFER.md) · [Earlier replay](REPLAY.md) · [Prior evidence](BACKGROUND.md)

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
