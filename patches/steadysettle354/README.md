# M9Cam 3.54 STEADYSETTLE — "still" means a steady aim

Parent: **3.53-metermemory** (27353). Candidate: **3.54-steadysettle** (27354). Test build. One
Java class changes, and no native library changes.

## Why

The 3.53 phone recording (15:39) showed the metering memory holding correctly: "AE hold" was
in the status line. But it re-metered only about every 2.7–3 s (at 7.7, 10.5 and 13.5 s), which
is the 2.5 s long-pan refresh, not a settle after a pan.

| Moment | What happened |
|---|---|
| 8.8–10.1 s, pointing still at a ceiling lamp | No re-meter; about 1.7 stops too bright |
| 10.5 s, moving away | The refresh applied the lamp's reading to a dark corner; about 1.4 stops too dark until 13.5 s |
| Start-up | First hold only at 6.3 s, though the view was steady much earlier |

Cause: "settled" required the smoothed gyroscope speed to stay below 4°/s for 300 ms. Hand
tremor at 8–12 Hz has a small amplitude but peaks well above that speed, so a steady hand rarely
counted as still. The 3.53 tests modelled tremor as slow wobble and missed this.

## Change

- **Steady aim.** "Still" now means every aim in the last 300 ms lies within 0.75° of the
  current one, taken from the integrated gyroscope turn. Tremor of a few tenths of a degree passes;
  a pan, even a slow one, does not.
- **Shorter convergence wait.** After a pan stops, the camera waits at most 0.6 s (was 1.0 s) for
  the phone's AE before re-metering.
- **Diagnostics.** The `meterMemory353` diagnostics add `settled`, `windowTurnDeg` and
  `settledTurnDeg`, and drop `settledDegPerSec`. The revision is `M9STEADYSETTLE354`.

Everything else is as in 3.53.

## Evidence

- New test `tenHertzHandTremorStillCountsAsSettled`:
  - models a 0.15° 10 Hz tremor (peaks above 8°/s);
  - start-up holds;
  - a pan re-meters within 10 frames of stopping;
  - 5 s of tremor alone never re-meters.

  Run against the 3.53 class, it fails: the camera never holds.
- `M9MeterMemoryTest`: 12/12 pass on the host. The settle-then-converge timing test now expects
  0.8–0.9 s (24–28 frames).
- `M9MeterMemory1A` compiles against 3.53 with no new errors.
- CI requires native libraries identical to a 3.53 rebuild.
