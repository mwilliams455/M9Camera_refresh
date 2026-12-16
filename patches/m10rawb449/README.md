# M9Cam 4.49 – M10-R Auto white balance

M10-R Auto uses the ported selector for temperature and tint. The sensor still
runs Camera2 Auto for preview formation, metadata and fallback. This is a
reconstruction of the M10-R selector on another sensor. Matching a physical
M10-R in every illuminant requires paired reference photographs.

- The viewfinder samples the existing 22 × 16 ungraded RGB texture. The colour
  worker inverts the matching frame's reported tone curve, matrix, gains and
  boost, then runs the M10-R classifier and gain checks. No new RAW stream,
  full-resolution preview copies or extra shutter measurements are requested.
  Session, sensor, control, exposure, timestamp and age checks limit reuse.
- At shutter time a unique, immutable camera context travels with the settings.
  The selector uses the delivered RAW statistics, physical sensor calibration
  and exposure metadata for that photograph. A registered source scale needs
  an exact stream match. Other supported sensors use their Camera2 matrices.
  The preview grid is never a photographic RAW or a DNG neutral.
- On a successful Auto selection, the app keeps both estimated temperature
  and tint. The previous 1.60 phone tint guard remains for legacy requests.
  Explicit WB controls keep their own white. Invalid, ambiguous, unsupported,
  locked or out-of-range observations retain the existing fallback.
- JPEG and DNG preparation share a selected source white. The diagnostic
  m10rPhotoWhiteBalance.route449 reports M10R_AUTO_RAW, MANUAL, CAMERA2_FALLBACK
  or LEGACY_RAW. Look for M10RAWB449 in the app log and M10R_AUTO_PREVIEW_GRID
  when a measured preview transform is drawn.

## Verification

The original golden pins stay intact. The integrated tests vary the phone
neutral with identical RAW inputs under daylight and tungsten, exercise
50 MP and manual WB, and compare the white from a quantised synthetic preview
grid with the corresponding RAW. Unit coverage includes gain inversion,
off-diagonal colour transforms, clipping, locks, shutter settings and stale
observations. The synthetic fixtures do not establish real lamp performance.

For field checks use M10-R, Auto, 1× and RAW + JPEG. Photograph a neutral
patch and coloured objects in daylight, under a filament lamp and under a warm
LED separately. Compare the live image with each saved JPEG and its diagnostics.
For calibration keep original camera DNG + JPEG pairs from the same scenes,
with Auto and a measured grey reference under each light.
