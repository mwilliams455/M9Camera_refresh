# M9Cam 4.53 — M10-R Auto under warm light

Auto can now use a measured white between 2500 K and the 2856 K lower end of the ordinary search grid. The lower limit is a conservative app choice. This adds no calibration record and makes no claim of parity with a Leica body under a particular lamp.

## Selection

The original two searches must agree at the warm endpoint. The selector then runs again at the proposed white. Its three integer gains must repeat exactly within two checks. The source and target interpolators each retain their existing endpoint limits. The target colour matrix stays at the factory warm endpoint at or below 2850 K. The estimated white remains free to vary.

At least 75% of the final weight must come from measured classes. The possible control states must agree to within 1/16 stop, with at least 70 admitted cells. The grid must contain at least 36 cells consistent with the sensor neutral spanning five rows and columns, plus at least 36 with distinctly different colours. Clipped and very dark cells cannot provide that support. The camera conversion must reproduce the measured gains and pass the source tint check. An unsupported result takes the established fallback.

## Highlights and stability

In this extension the highlight check compares the brightest fifth of the shaded sensor grid with the estimate. It sets aside colours beyond a quarter stop of the selector. More than 70% of the remaining cells and at least a third of all bright cells must agree. The measured patch must be close to the illuminant locus. An individual patch can be as warm as 2400 K, with a tighter 0.003 uv tint limit. The selector and the corrected white both retain the 2500 K floor. The optional shift is capped at 1/8 stop per channel and keeps at least one third of the selector in log gain space. Weak highlight evidence leaves the verified estimate in place.

The viewfinder uses the timestamp-matched grid and its current temporal filter. The shutter uses the corresponding photographic RAW independently. No extra frame is requested. The JPEG and DNG share the selected source white. Manual WB, locked controls, ordinary in-range estimates and other renderers retain their existing paths.

## Testing

The unit tests cover evidence requirements, clipped cells, dark and uniformly coloured scenes, different sensor profiles, bounded refinement and the original grid limits. A synthetic 12 MP RAW in the native render job must use the extension in the viewfinder and photo. Changing only Camera2's reported neutral must leave the image hash and DNG source neutral unchanged.

For a hardware check, use Auto, RAW + JPEG and warm indoor light. Pan between a neutral surface with coloured objects and another part of the room. Then return to daylight. In the photo JSON look for M10R_AUTO_RAW in m10rPhotoWhiteBalance.route449 and true in warmAuto453. The original estimate is targetKelvin. The final estimate is effectiveKelvin452. Inspect m10rWbSelector3Y.peerCalibrationTrial.warmCheck453 for evidence counts. The preview logs GRID_WARM453, with a NEUTRAL452 suffix when adjusted. A camera log or recording is needed to judge actual viewfinder transitions.
