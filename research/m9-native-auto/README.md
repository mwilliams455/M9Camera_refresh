# M9 Auto white balance research

**19 December 2026 · Research only · No change to the app**

Can each physical RAW camera supply a better input to the M9 no-flash white estimator, without an Adobe profile, a phone-specific fit or a fixed warmth adjustment? The two native reference illuminants fix one daylight failure. The change also causes errors under LEDs. Keep it diagnostic.

## Resume here

Read [the latest results](FINDINGS.md) first. In the 20-frame forced replay, the step that maps the virtual M9 white back to the phone had the largest effect in nine of 11 skin samples, including all three lamp cases. Holding the downstream matrix fixed left the same count. Requiring support from coloured blocks eliminated the three original peer LED errors but also eliminated the good mixture decision. The rule made no changes in 2,310 peer trials.

**Next experiment** — Separate starting-white drift from the incremental gain chosen by Auto. Keep the original starting phone white fixed and compare the relative change in virtual M9 space with the corresponding change in phone space. Start with identity and round-trip controls. See [the experiment design](FINDINGS.md#next-discriminating-experiment). Preserve the production scene selector, sRGB, skin settings and Tungsten Guard preference. No APK was built.

From the repository root with Python and NumPy installed, run

```shell
python research/m9-native-auto/check.py
```

[Replay guide and data definitions](REPLAY.md) · [Prior evidence](BACKGROUND.md) · [Latest measurements](evidence/support.csv) · [Skin and grey results](evidence/region_summary.csv)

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
