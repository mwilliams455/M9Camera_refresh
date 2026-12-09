# M9 colour photo lands on the planned exposure in 4.13

From 4.12 the M9 colour photo is rendered as exposed: TC20 no longer corrects brightness after
capture. That made one older stage matter for brightness. M9METERTIMING (3.56–3.58) sits
between the exposure plan and the shutter and gives the exposure the M9's meter timing. Its
own scene reading follows the scene at once, and its level is matched to the plan only slowly
(8% per reading at most five times a second), and not at all while the phone's AE reports that
it is still adjusting. Until 4.11, an exposure that landed off the plan only cost noise,
because TC20 put the brightness back. From 4.12 it is the photo's brightness.

## Evidence: the first 4.12 sample (9 December, star on the tree, 14:11)

From `IMG_20261209_141135_…_M9_M9_PRIMARY.json`:

| | log2 energy (ISO·ns) | EV vs plan |
|---|---|---|
| Plan: phone reference + planner lift (+0.25) + brightness decision (−0.25) | 35.902 | 0 |
| Meter-timing reading (code-118 ladder) | 35.519 | −0.38 |
| Learned level offset | −0.114 | needed +0.383 |
| Captured (ISO 1600, 30.05 ms) | 35.485 | **−0.42** |

The phone's AE reported adjusting on 16 of the last 44 readings (`alignHeldUnsettled`), so
the offset had not caught up with the current framing. The renderer measured the photo's
median at 0.0887, at the target (`toneForensics1A.medianToTargetRatio` 1.012). The 4.11 photo
of the same scene ended at 0.1093 after TC20, so the 4.12 photo came out about 0.3 EV darker
than 4.11 when it was meant to be brighter.

4.12 also added a certain delay of its own. Its brightness decision was part of the plan's
energy, so it reached the shutter only as fast as the level alignment: about two-thirds of
the way after a dozen settled readings (1 − 0.92¹²), roughly 2.5–3 s.

## What changes (M9 colour only)

- **The brightness decision acts outside the meter timing,** like exposure compensation. The
  plan now carries it (`M9ExposurePlan1A.tonePlacementEv`, copied by every `with…` method),
  and `CaptureController.applyM9MeterTiming356` passes `userEv + tonePlacementEv` as the amount
  added after the timing's smoothing. The decision is already smoothed where it is made (at
  most 0.125 EV per 250 ms sample, 0.04 EV deadband).
- **The level is matched to the plan as soon as the phone's AE settles.** When a fresh probe
  reading arrives with the phone's AE settled and it had reported adjusting since the last
  alignment, the offset is set so our reading equals the plan, instead of creeping towards it.
  The 4:2:1:1 smoothing and the M10-R deadband still apply, so the exposure reaches the plan
  over four readings (about 0.8 s) after the phone settles. Counted in `settleRealigns`.
- **Unchanged while settled:** the slow alignment (`ALIGN` 0.08, `FAST_ALIGN` 0.5 beyond 1 EV)
  still runs, so the phone's AE wander does not move the picture. While the phone's AE is
  adjusting, the level is still held.
- **Diagnostics:** `meterTiming356` keeps revision `M9METERTIMING358` (the installer check
  requires it from 3.58 on) and adds `levelRevision` (`M9METERLEVEL413` for colour, null for
  Monochrom), `realignOnSettle`, `settleRealigns` and `outsideEv` (user EV plus the brightness
  decision).
- **Installer check:** `patches/exactperf1a/package.py` requires `M9METERLEVEL413`,
  `settleRealigns` and `realignOnSettle` in the app from 4.13 on.
- **Version:** 4.13-meter-level, version code 27413.

## What does not change

- **Monochrom:** its meter timing keeps the 3.58 behaviour (`realignOnSettle` false); it
  still has its own normaliser after capture.
- **M10-R:** a different exposure path.
- **Renderers:** no rendering code changes, so every golden render pin holds.
- **AE lock, tap metering, manual exposure and bracketing:** they already bypass the meter
  timing.
- **The brightness decision itself** (`M9TonePlacement412`) and the planner's lift.

## Not addressed here

In both the 4.11 and the 4.12 photo of the same scene, the live view's neutral measurement read
the scene 0.25 and 0.29 EV brighter than the photo renderer measured it at the same exposure
(live 0.1664 vs photo 0.1397, and 0.1454 vs 0.1188, after removing each capture's exposure
difference). 4.12's band was derived from photo-renderer measurements, so on this scene the
live view decided to darken by 0.25 EV when the renderer would have left it alone. Both
samples are of one scene; more scenes are needed before this is corrected.

## Checks

- **Unit tests:** `M9MeterLevel413Test` (7):
  - colour reaches the plan four readings after the phone settles (10.25 on the first, 10.5 on
    the fourth); the Monochrom constructor still creeps (below 10.2);
  - phone AE wander while settled still does not move the picture;
  - a searching phone AE is still not trusted;
  - the brightness decision acts at once and does not pull the level offset;
  - the plan keeps the decision through every copy method and rejects a non-finite one.
- `M9MeterTimingTest` (19), `M9TonePlacement412Test` (11), `M9PreviewBrightnessTest` (13),
  `M9AeLockTest`, `M9BracketTest`, `M9AutoIsoTest`, `M9LeicaEvTest` and `M9SelfTimerTest` pass
  unchanged.
- **CI's selected suites** (`scripts/ci/verify_tests.py --run`) and the golden renders.
