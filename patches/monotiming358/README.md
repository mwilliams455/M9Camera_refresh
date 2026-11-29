# M9Cam 3.58 MONOTIMING — M9 meter timing for Monochrom

Parent: **3.57-fastrecover** (27357). Candidate: **3.58-monotiming** (27358). Test build. Colour M9
behaviour is unchanged; Monochrom gets the same meter timing. No native library changes.

## Why

A Monochrom screen recording (29 Nov, 07:32) showed the behaviour the colour profile had before
3.56:
- **Constant changes:** the exposure readout changed about 5 times a second (about 90 changes in
  16 s), with constant ISO/shutter swaps at similar brightness (1/75 s ISO 2406 ↔ 1/40 s ISO 1284).
- **Creep while still:** from about 13 s the preview darkened by nearly 3 stops while the phone
  was steady.
- **Dips:** dips and slow recoveries after pans.

Monochrom has its own exposure pipeline (`MonoExposurePlan1A`, `MonoIsoExpoSelector`, its own
store, AE-L and bracketing), which 3.56–3.57 deliberately left alone. The M9 Monochrom shares the
M9's body controller, so the same M9 meter timing is faithful there.

## Change

1. **Our own Monochrom reading.**
   - Source: the existing Monochrom GPU probe already measures the centre-weighted median of linear
     luminance. Divided by the scale it was drawn with, that median is at the frame's actual
     exposure.
   - Reading: `log2(0.18 × actual energy ÷ median)`, the exposure that puts the median at 18%.
   - Validity: the reading is independent of the phone's AE. Probes that are too dark (scaled
     median under 0.002) or clipped (over 0.95) are not used.
2. **Same timing as the colour profile** (`M9MeterTiming1A`, its own probe mailbox):
   - 4:2:1:1 smoothing over the last four readings and the 25/256 EV deadband;
   - changes over 2 EV land at once;
   - the level aligns with the existing Monochrom pipeline only while the phone's AE is settled;
   - EV compensation acts immediately.
3. **M9 cadence for both profiles.** Readings are taken at most every 200 ms, as the M9 body
   controller does, whatever the probe rate. The colour probe (250 ms) is unaffected.
4. **On-screen glide.** Exposure changes glide over 250 ms in the Monochrom renderer.
   - The glide multiplies only the pixels. The plan store keeps the plan's own scale for capture.
   - The probe is told the scale its pixels were actually drawn with, so the glide never feeds
     back into the meter.
5. **Leica behaviour.**
   - AE-L holds what is shown.
   - Camera change, AE-L release and leaving Photo/Motion take a fresh reading.
   - Tap-metering, manual ISO/shutter and bracket frames bypass the timing.
6. **Switch.** "M9 meter timing" now appears in the Monochrom menu too, as one shared setting.
   Off restores the previous Monochrom behaviour.
7. **Visibility.**
   - The status line shows `| M9 meter` in Monochrom while it is active.
   - Monochrom photo diagnostics gain a `meterTiming358` block.
   - The plan's auto reason gains `+m9_meter_timing` when the timing changed its exposure.

## Evidence

- `M9MeterTimingTest`: 19 tests, 18 on the host (the settings test needs Mockito and runs in CI).
  New tests:
  - the Monochrom reading ignoring the phone's exposure;
  - too-dark, clipped and unknown probes being rejected;
  - Monochrom having its own probe mailbox, so colour probes never reach it;
  - ±0.3 EV phone wander leaving the Monochrom picture unchanged;
  - a 30 Hz probe still giving about 5 readings a second.
- All colour timing tests pass unchanged. `M9DisplayEaseTest` and `M9MeterMemoryTest` still pass
  (18 tests).
- All changed Java files compile against 3.57 with no new errors.
- CI requires native libraries identical to a 3.57 rebuild.
