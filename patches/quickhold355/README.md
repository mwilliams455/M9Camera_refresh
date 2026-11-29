# M9Cam 3.55 QUICKHOLD — hold soon after start-up even if the phone's reading wanders

Parent: **3.54-steadysettle** (27354). Candidate: **3.55-quickhold** (27355). Test build. One
Java class changes, and no native library changes.

## Why

The 3.54 phone recording (16:57, "Settle, then meter" and centre-weighted metering both on)
showed the 3.54 settle fix working:
- **Re-meter on stopping:** after a pan ending at about 12.3 s, the hold dropped at 13.0 s, the
  exposure changed in one step at 13.3 s (1/76 s → 1/335 s), and the hold returned at once.
- **Holding:** the exposure stayed exactly 1/76 s from 7.9 to 13.2 s.

But the first hold came only at about 8.2 s, roughly 6 s after the camera opened:
- In the dim room the phone's AE wandered by about ±0.3 EV.
- Its ISO/shutter split jumped too, for example 1/104 s at ISO 1046 ↔ 1/240 s at ISO 2446.
- The memory waited for the live reading to stay within 0.1 EV for 250 ms, so the preview
  metered continuously, with about 30 exposure changes in 6 s.

## Change

- **Steady-aim fallback.** While metering live (start-up, lens switch, after AE-L release or a
  re-meter timeout), once the aim has been steady for 0.7 s, the shown exposure is held, even if
  the phone's reading keeps wandering or its AE has not reported converged.
- **Self-correction.** If that held value is half a stop or more off, the existing light-change
  check re-meters in one step after 0.7 s, plus up to 0.6 s while the phone's AE settles.
- **Quick path kept.** A converged, stable reading still holds sooner, after 250 ms.
- **Diagnostics.** They add `lastEngageReason`: `settled_reading`, `steady_aim` or `remetered`.
  The revision is `M9QUICKHOLD355`.

## Evidence

- New test `wanderingPhoneExposureStillHoldsOnceTheAimIsSteady` covers a phone reading
  wandering a third of a stop with no convergence:
  - the camera holds about 0.7 s after the aim becomes steady;
  - the third-of-a-stop wander never re-meters;
  - a 0.8 EV error is corrected in one step.
- The start-up test is rewritten as `startUpHoldsASettledReadingQuicklyButNeverWhileMoving`.
- `M9MeterMemoryTest`: 13/13 pass on the host. Both start-up tests fail against the 3.54 class.
- `M9MeterMemory1A` compiles against 3.54 with no new errors.
- CI requires native libraries identical to a 3.54 rebuild.
