# M9Cam 3.57 FASTRECOVER — big exposure changes settle at M9 speed

Parent: **3.56-metertiming** (27356). Candidate: **3.57-fastrecover** (27357). Test build. Only the
M9 meter timing changes, and no native library changes. The "M9 meter timing" switch still
restores 3.55 when off.

## Why

The 3.56 recording (19:19) confirmed the M9 meter timing: smooth glides, a still exposure when
still (1/64 s held 2.2 s, 1/101 s held 1.5 s), and the ceiling light handled sensibly. But very
large changes were slow:
- **Up to the light:** about 2 s to darken by about 5.3 stops.
- **Back down to the dark room:** from about 14.5 s the preview went almost black, then took
  1.5–2 s to recover +5.8 stops, with a slow tail to about 17 s.

An M9 closes 75% of such a step in about 0.4 s and all of it in about 0.8 s.

Cause:
- **The ladder couldn't see it.** The probe ladder covers 0 to +2.5 EV (plus 1 EV of
  extrapolation), so a 5–6 stop jump falls outside it, and the meter correctly followed the
  pipeline instead.
- **The pipeline was still ramping.** That pipeline value follows the phone's own AE, which ramps
  slowly after a big change.
- **The re-alignment baked in the lag.** When our reading returned, 3.56 re-aligned its level
  offset to that still-lagging value, then crept up at 8% per reading.

## Change

1. **The learned level offset survives fallbacks.** When our reading returns, it lands on the
   right exposure at once.
2. **Alignment only while the phone's AE is settled.** The offset aligns only when the AE reports
   converged, flash-required or locked. While it is searching after a big change, its value is not
   trusted.
3. **Big changes skip the 4:2:1:1 smoothing.** Changes over 2 EV land at once, with the 250 ms
   on-screen glide kept. Smaller changes are smoothed exactly as in 3.56.

Diagnostics (`meterTiming356` block) add:
- `bigChanges` and `alignHeldUnsettled` counts;
- `bigChangeEv`;
- revision `M9METERTIMING357`.

## Evidence

- `M9MeterTimingTest`: 16 tests, 15 on the host (the settings test needs Mockito and runs in CI).
  New tests:
  - a 3-stop change landing at once;
  - a simulated ceiling-light-to-dark-room sequence that lands on the learned exposure the moment
    the reading returns, rather than on the lagging phone value;
  - the level ignoring a searching phone AE for 20 readings, then aligning once settled.
- All 3.56 timing tests still pass unchanged. `M9DisplayEaseTest` and `M9MeterMemoryTest` still
  pass (18 tests).
- Changed Java compiles against 3.56 with no new errors.
- CI requires native libraries identical to a 3.56 rebuild.
