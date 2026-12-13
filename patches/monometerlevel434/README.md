# Monochrom photo lands on its planned exposure in 4.34

Parent: **4.33-mono-grey** (27433). Candidate: **4.34-mono-meter-level** (27434). It changes
when Monochrom mode's exposure level follows the plan, not the plan itself, the renderer or any
colour mode. No native library changes.

## Why

Monochrom mode copies the M9's meter rhythm (`M9METERTIMING358`): a reading about every 200 ms,
smoothed 4:2:1:1. Its job is timing only. The level should stay the planner's. In 4.13 M9 colour
was changed to match the plan as soon as the phone's AE settles (`M9METERLEVEL413`). Monochrom
kept the slow alignment, 8% of the gap per reading, because it was meant to have its own
correction after capture.

Two 4.33 Monochrom photos show that correction now applies 0 EV and the photo is rendered as
exposed. Each sidecar records the plan (`pipelineLog2`) and what was shown and captured
(`outputLog2`) at the shutter:

| Photo | Plan (log2) | Captured (log2) | Captured vs plan | Phone AE adjusting, readings |
|---|---|---|---|---|
| 09:34, backlit by a window | 32.955 | 32.399 | −0.56 EV | 2 |
| 09:38, room with blue walls | 34.528 | 34.094 | −0.43 EV | 6 |

The capture energies agree: plan ISO 773 × 10 ms (+0.107 EV placement), captured ISO 200 ×
28.3 ms; plan ISO 2478 × 10 ms, captured ISO 640 × 28.6 ms.

## What changes (Monochrom only)

- `M9MeterTiming1A.monochrom()` makes the Monochrom timing: its own probe mailbox
  (`MONO_PROBES`), the M9 cadence, and realign on settle, the same rule as M9 colour since 4.13.
  When the phone's AE settles after adjusting, the level offset is matched to the plan at once.
  The photo is on the plan four readings (about 0.8 s) later. While the phone's AE stays settled,
  the slow alignment is unchanged, so its small wander still does not move the picture.
- `CaptureController` uses it for `monoMeterTiming`. The live view and the photo take the same
  timed plan, so both change together.
- The one-argument constructor keeps the 358 behaviour for tests; no pipeline uses it.

## What it does to the two samples (Standard contrast, curve02)

| | Captured (L*) | On the plan (L*) |
|---|---|---|
| 09:34 hand | 30 | 42 |
| 09:34 ceiling | 39 | 51 |
| 09:34 blinds | 52 | 64 |
| 09:38 walls | 38 | 47 |
| 09:38 door | 44 | 53 |
| 09:38 white car roof | 70 | 79 |

The plan's own highlight guard (live q99.8 ≤ 0.92) is unchanged, so the blinds stay clear of
clipping.

## What does not change

- The Monochrom plan: phone AE reference, placement assist and its highlight budget, user EV, the
  M9 Auto ISO rule, Slowest speed.
- AE lock, tap metering, manual ISO or shutter and bracketing: they already bypass the timing.
- M9 colour (still `M9METERLEVEL413`), M10-R, every renderer. No golden render pin changes.

## Limits

- Realign on settle needs the phone's AE to have adjusted since the last alignment. Both samples
  show it had (2 and 6 readings), but the sidecars carry no per-frame history, so whether that
  came after the drift cannot be replayed. If the phone's AE stays settled while the framing
  changes, the level still creeps as in M9 colour.
- Whether the plan's level matches a real M Monochrom JPEG is not checked: no out-of-camera
  M Monochrom JPEG at 0 EV in A mode is available (the Huff charts are Camera Raw renders, the
  Bottazzini shots are manual). The placement probe's reference level (0.107 × 8192/10000, from
  the M9's after-capture correction, and one Typ 246 photo) would put the 09:38 photo about
  0.6 EV above that level; that correction was retired for M9 colour in 4.12.
- Monochrom still meters with the phone's own AE regions; M9 colour has used centre-weighted
  regions since 3.51. That is not changed here.

## Diagnostics

- `meterTiming358` in the Monochrom sidecar and live pair now reports `realignOnSettle` true,
  `levelRevision` `MONOMETERLEVEL434` and `settleRealigns`. `pipelineLog2` minus `outputLog2`
  at the shutter is the captured photo's distance from the plan.

## Checks

- **Unit tests:** `MonoMeterLevel434Test` (5):
  - a plan 0.5 EV above our reading is reached four readings after the phone settles;
  - a plan 0.5 EV below it is reached the same way;
  - phone AE wander while settled still does not move the picture;
  - colour probes never reach the Monochrom meter;
  - diagnostics name `MONOMETERLEVEL434`, and colour still reports `M9METERLEVEL413`.
- The existing `M9MeterTimingTest` and the timing tests of `M9MeterLevel413Test` pass unchanged.
- **Installer check:** `patches/exactperf1a/package.py` requires `MONOMETERLEVEL434` and
  `levelRevision` in the app from 4.34 on.
- **Version:** 4.34-mono-meter-level, version code 27434.
