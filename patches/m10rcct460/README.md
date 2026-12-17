# M10-R 4.60 · Camera2 temperature and tint diagnostics

This is a still-photo observation build based on 4.59. Its purpose is to check whether
the camera advertises and actually returns the optional CCT and tint estimates during
Auto white balance. The earlier per-frame projection experiment stays offline.

## Capture

Use M10-R and Auto white balance with the usual diagnostic sidecar export. Start with
one settled, full main-camera still at native zoom. Check its matching JSON before
collecting a longer series. If a pair is available, repeat with the same neutral
object under daylight, a warm lamp and green-tinted light. Keep a few repeats in each
lighting condition. The object is for comparison only.

## Sidecar

Look under `rendererDiagnostics.m10rWhiteBalanceProbe1D.camera2CctProbe`. The block has
`probe=M10R_CCT460`, `revision=1` and `applied=false`. It records the existing result's
frame and sensor timestamp, SDK, available modes, temperature range, advertised keys,
actual temperature in kelvin, original signed tint, Auto mode, convergence and lock.
The probe enumerates public Camera2 keys by name and never requests CCT mode.

- `PAIR_RECORDED` means a complete pair is available for comparison. Zero tint is valid.
- `NO_PAIR` and `PARTIAL` distinguish missing values from zero. Compare the advertised
  keys and per-key errors with the actual results. Absence in one frame does not prove
  a device lacks the capability.
- `TINT_AT_LIMIT`, `INVALID` and `RANGE_CONFLICT` keep uncertain readings separate.
- `NOT_CONFIRMED_AUTO` and `UNSETTLED_OR_LOCKED` keep manual, unknown or changing
  states out of the comparison. Missing context and read errors are reported separately.

Before interpreting a pair, verify `rawBinding4A` identity, exact sensor neutral, frame
numbers and timestamps for the RAW, source and renderer. Reject contradictory mode
support. Never treat the raw tint integer as a direct renderer Duv value. A complete
pair could reuse the same underlying estimate as the sensor neutral.

The patch adds one call in the existing still diagnostics, one reader, six tests and
version metadata. It changes no capture requests, AWB state, routing, lens choice,
firmware logic, renderer inputs, preview or photo pixels. Optional read failures are
isolated from the original record. There is no camera-specific calibration or lookup.
The installer check requires the probe class, keys and status markers in DEX.

[Android Camera2 result fields](https://developer.android.com/reference/android/hardware/camera2/CaptureResult#COLOR_CORRECTION_COLOR_TINT)
