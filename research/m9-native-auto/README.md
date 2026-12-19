# M9 Auto white balance research

**19 December 2026 · Research only · No change to the app**

Can each physical RAW camera supply a better input to the M9 no-flash white estimator, without an Adobe profile, a phone-specific fit or a fixed warmth adjustment? The two native reference illuminants fix one daylight failure. The change also causes errors under LEDs. Keep it diagnostic.

## Resume here

Read [the controlled white and colour comparison](ISOLATION.md) first. It supersedes the cross-sensor interpretation of [the previous gain study](TRANSFER.md). The earlier skin and peer results used different surfaces, targets and output matrices.

- At a fixed starting white, changing class assignments accounted for +0.432 of the +0.533 earlier peer error. At 3500 K a repeated patch moved into class 13 on one sensor and out of it on another.
- Replaying the same white decisions without the app's old chart adjustment reversed the original skin result. Check the estimator and colour conversion separately.
- In mixed scenes with identical materials, revising only the colour response into Auto reduced mean skin, chart and grey error on all seven other models. It still worsened the earlier palette. Keep it diagnostic.
- In the 4.63 replay the firmware path had zero selector weight on all 20 phone grids. Treat the forced measurements separately from actual output.

**Next step** — [Capture the same physical surfaces under controlled light](ISOLATION.md#phone-samples-and-next-decision). Preserve the original white and inverse. Compare the input-only change against the original and log the actual branch, class transitions and area weights. Preserve sRGB, the existing Tungsten Guard preference and the current skin controls. No app code changed.

From the repository root with Python and NumPy installed, run

```shell
python research/m9-native-auto/check_isolation.py
python research/m9-native-auto/check.py
```

[New test inputs and full commands](ISOLATION.md#reproduce-the-tests) · [Earlier replay guide](REPLAY.md) · [Prior evidence](BACKGROUND.md) · [New matched results](evidence/common_results.csv) · [Sample shifts](evidence/region_controls.csv)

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
