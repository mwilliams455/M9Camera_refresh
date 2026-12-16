# M9Cam 4.52 — M10-R Auto WB under warm light

The M10-R selector can reach a stable solution that renders neutral highlights blue.
This build checks a successful selector result against the brightest reliable
sensor measurements. It keeps the sensor calibration and the original CA9
gain verification. These new checks are empirical app logic. They make no
claim of exact Leica hardware behaviour.

## When the estimate can change

- Only M10-R Auto WB is eligible. Locked WB, manual WB, presets and
  unbound or inconclusive results keep their established paths. No model
  name, previous photo, saved manual setting or phone AWB vote enters the check.
- The viewfinder uses the existing matched grid after inverting the phone's
  colour processing. The photo uses the same shutter RAW that feeds the JPEG
  and DNG paths. On RAW the check accounts for relative lens shading at cell
  centres and excludes cells containing clipped samples. It takes no extra frame.
- The brightest fifth of the 22 × 16 grid has to agree on both red/green
  and blue/green ratios across at least five rows and columns. The rest of
  the scene must contain other colours. Dark, clipped, divided or uniform
  scenes cannot provide this evidence. A second test uses the sensor's own
  calibration to reject colours away from the illuminant locus.
- The measured neutral can shift either channel by at most 0.25 stops.
  Its influence tapers to zero by 4500 K on the calibrated Auto path.
  The 4.50 temporal filter and all 4.51 brightness logic remain in place.

A pale coloured surface lit like a neutral can still mislead a single
frame. A change in white balance also changes the derived colour matrices.
The test checks agreement on white, not a camera-wide calibration.

## Verification

The 15 unit tests cover agreement, disagreement, uniform paint, clipping,
weak light, highlights confined to a narrow strip, shading, another sensor
response, daylight and the correction limit. The Android golden render test
also passes a synthetic scene through both colour preparations and compares
their neutral, CA9 gains and display matrix. Clipped samples must keep the
original selection.

For a handset test, repeat a warm-lit view with an off-white surface and
coloured objects. Pan away, return, then check daylight. Inspect
`m10rPhotoWhiteBalance.neutralCheck452` in the capture JSON. The original
`targetKelvin` and `targetGainsRGB` describe the selector. The final
values are `effectiveKelvin452`, `physicalAsShotNeutral` and
`renderedGainsRGB`. The viewfinder logs `GRID_NEUTRAL452` when the
refined estimate was offered to the display filter.
