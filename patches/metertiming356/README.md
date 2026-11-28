# M9Cam 3.56 METERTIMING — M9 meter timing on our own scene reading

Parent: **3.55-quickhold** (27355). Candidate: **3.56-metertiming** (27356). Test build. It changes
how the preview exposure moves over time, not colour, tone or the long-run exposure level, and no
native library changes. Switch: M9 settings → Capture → **M9 meter timing** (default on). Turning
it off restores 3.55 exactly ("Settle, then meter" as configured).

## Why

The 3.52–3.55 metering memory held the exposure while the phone moved. That is not how a Leica
behaves:
- **Both meter continuously.** Firmware research on the M9 body controller (1.216) and the
  M10-R exposure engine shows both cameras meter all the time.
- **Lock freezes the last reading.** AE lock keeps the last completed value rather than taking a
  special new one.
- **Neither waits for the phone to settle.**

In the 3.55 recording, slow pans with the exposure held drifted 1.3–2.3 stops before a 2–2.4
stop correction.

## M9 and M10-R, from the firmware research

| | M9 (BODY 1.216) | M10-R |
|---|---|---|
| Exposure maths | `EvDiff = 5 + Tv − Sv − Bv + Override`, Q8.8 | Same APEX domain, Q8.8 |
| Meter updates | TTL Bv every 200 ms (5 Hz); each sample is a 10-conversion mean over about 9 ms | Event-driven |
| New Bv | Always stored; no deadband | Stored only if it moves 25/256 EV (≈0.1 EV) or more |
| Smoothing | Reported residual: weighted mean of the last four, 4:2:1:1 ÷ 8 (ordinary cycle) | None known beyond the deadband |
| Lock | Second pressure point holds the last completed reading | Half-press freezes the continuously updated Bv |
| Wake | Fresh TTL reading before the first calculation | — |

Raw-byte spot checks of the M9 anchors (scheduler table 0xC0490, timer reloads 6249 and 1000,
Bv store 0x1D9C, residual store 0x1DB8, lock-skip flags, release preparation) all matched. Firmware
SHA-256: `4f962bb7…6d20`.

## Change

1. **Our own meter.** Each preview probe already renders an 11-step ladder (0 to +2.5 EV) above
   the phone's reference exposure. The exposure at which the centre-weighted median reaches
   code 118 is a scene reading that does not move when the phone's AE wanders, because the
   reference cancels out. It extrapolates up to 1 EV beyond the ladder.
2. **Same level as 3.55.**
   - The shown exposure follows that reading at once.
   - An offset aligns it slowly (8% per reading, about 3 s) with what the existing M9 pipeline
     would show. When they disagree by more than 1 EV, for example a highlight-safety pull-down,
     it aligns quickly (50%).
   - Only the timing changes, not the look.
3. **M9 timing.**
   - Each reading (4 per second, the probe rate) is smoothed 4:2:1:1 over the last four, then the
     M10-R 25/256 EV deadband applies.
   - On screen every change glides over one reading interval (250 ms).
   - EV compensation acts immediately, added outside the smoothing.
4. **Leica lock and wake.**
   - AE-L holds what is shown.
   - Camera open, lens switch and AE-L release take a fresh reading at once.
5. **Bypasses.**
   - Tap-metering, manual ISO or shutter, bracketing and Monochrom are unchanged.
   - Without probe readings (for example EV compensation set), the pipeline value is smoothed
     the same way.
6. **Takes precedence over "Settle, then meter".** With M9 meter timing on, the motion memory
   is off. The status line shows `| M9 meter`.

The plan's reference, placement and allocation stay those of the live plan. Only the shown and
captured energy changes, shutter time first, then ISO within the device range.

## Diagnostics

The render JSON's `meterMemory353` block gains `meterTiming356`, with:
- whether it is enabled;
- the source of the last reading (wake, probe or pipeline);
- output, last-reading and pipeline log2 energies, and the alignment offset;
- reading, probe, fallback and deadband-hold counts;
- the target code, weights and deadband.

## Evidence

- `M9MeterTimingTest` (13 tests) covers:
  - ladder invariance to where the phone put its reference;
  - extrapolation limits;
  - wake taking the current value;
  - ±0.3 EV phone wander not moving the result at all;
  - a 1 EV scene step following 0.5 → 0.75 → 0.875 → 1.0;
  - holding between readings;
  - slow alignment, and fast alignment when far off;
  - the deadband;
  - immediate EV compensation;
  - the fallback cadence;
  - reset;
  - the setting (Mockito, CI only);
  - the diagnostics.
- 12 tests pass on the host. `M9DisplayEaseTest` and `M9MeterMemoryTest` still pass (18 tests).
- All changed Java files compile against 3.55 with no new errors.
- CI requires native libraries identical to a 3.55 rebuild.

## Rollback

Turn **M9 meter timing** off on the phone to get 3.55 behaviour, or reinstall the 3.55 installer.
