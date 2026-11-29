# M9Cam 3.60 METERCLEANUP — remove "Settle, then meter"

Parent: **3.59-autoisorule** (27359). Candidate: **3.60-metercleanup** (27360). Clean-up build:
with the default settings the exposure behaviour is the same as 3.59. No native library changes.

## Why

"Settle, then meter" (3.52–3.55) held the exposure while the phone moved and re-metered once it
settled. M9 meter timing (3.56–3.58) replaced it: since 3.56 the memory only ran with M9 meter
timing switched off, and the user confirmed the timing, the Monochrom timing and the M9 Auto ISO
rule on the phone. The old code still ran every preview frame. It:
- updated its state machine;
- computed a neutral reference allocation for each frame;
- integrated gyro turns.

## Removed

- `M9MeterMemory1A` (hold / re-meter state machine) and `M9SettleMeter1A` (switch).
- The "Settle, then meter" switch (`pref_m9_settle_meter`) and its strings.
- The automatic AE hold in `M9AeLock1A`: `engageAutomatic`, `releaseAutomatic` and
  `isAutomaticHold`. The class is back to its 3.51 form, where only the user's AE-L holds.
- The one-step re-meter in `M9AutoExposure2D`: `settleAfterHold` and the `settleAcquire*` state.
  Also its accessors `placementAcquired()` and `settleAcquireCount()`.
- Gyro rotation speed and turn integration (`angularSpeedDegPerSec`, `angularSampleNs`,
  `turnDegrees`). `Gyro` is back to its 3.51 form.
- Controller wiring: `updateM9MeterMemory353`, `neutralReferenceLog2M9353`, `m9LastLivePlanLog2`
  and the "AE hold" status tag.
- Tests: `M9MeterMemoryTest` (13), `M9SettleMeterTest` (2), `M9AeLockAutomaticTest` (4).

## Kept, so the default behaviour does not change

- **Steady gate** (`M9STEADYGATE351`): it holds single quarter-stop placement moves until they
  persist. 3.52–3.59 tied it to "Settle, then meter" (default on), so it is now always on.
- **Status tag:** "M9 meter" still shows while M9 meter timing is metering, hidden under AE-L.
- **On-screen easing:** follows M9 meter timing only.
- **Photo diagnostics:** the colour photo record now holds the meter timing state at the
  shutter (`meterTiming356`), instead of the memory's state (`meterMemory353`).
- **"M9 meter timing" off:** gives plain continuous metering. Its summary now says so.

## Tests

- Host JVM: `M9AeLockTest` 8, `M9AutoIsoRuleTest` 12, `M9DisplayEaseTest` 5 and
  `M9MeterTimingTest` 18 (non-Mockito); all 43 pass.
- javac on every changed file: no errors (3.59: none either).
- Packager: the removed markers (`pref_m9_settle_meter`, `M9METERMEMORY353`, `meterMemory353`,
  `settleAcquireCount`, `AE hold` …) must be absent from the dex, and the switch absent from both
  menus. `M9STEADYGATE351`, `steadyGateEnabled` and `meterTiming356` must be present.
- `verify_tests.py` expects the three removed suites only when their files exist.
- Also fixed:
  - the packager's 3.58 menu check (a 3.59 edit had split its `if`/`elif`);
  - stale step names in the workflow.
