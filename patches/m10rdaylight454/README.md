# M9Cam 4.54 — M10-R daylight Auto test

This branch stages 4.54 on the verified 4.53 source. It tests a daylight adjustment inferred from reference replays. The adjustment is an app policy, with no claim to reproduce a Leica firmware routine.

## Scope

* Only measured M10-R Auto candidates enter the shared correction. Preserve the 4.53 warm estimator, 4.52 neutral refinement, manual white balance, locked white, other renderers and the existing fallback policy.
* Fade in over EV100 7–8 and 4000–4500 K, then fade out from 6500 to 7000 K. Require a spread above 1/16 stop across the fixed-profile selector solutions and measured class weight below 75% of the total. At full strength interpolate halfway towards D65 in M10-R log gains, limited to 1/8 stop per channel before rounding. Missing evidence gives no adjustment.
* Reconstruct the physical neutral through the current sensor calibration. Verify the resulting M10-R gains within one integer code. Retain the original solution if any part fails. Feed the same prepared colour into the photo render and its as-shot metadata.
* Hold the weight through minor reframing. Require at least four distinct votes over at least 750 ms for a sustained shift. Drop the hold on an epoch change, long gap or large change in illumination. Existing preview smoothing still controls the displayed white.
* At release freeze only the strength and its validity evidence from a drawn grid in the same session, camera and epoch. The RAW frame measures its own white and uses this strength only if it remains eligible, falls within 1.25 s of the observation and agrees within 0.8 EV and 20 mired. Otherwise use its own decision. A queued render cannot borrow a later viewfinder reading.

## Checking a build

Run the 12 policy tests and the synthetic daylight round trip in the M10-R golden render job. Inspect the live GRID_DAYLIGHT454 log and the photo m10rPhotoWhiteBalance.daylight454 object. The DRAWN basis means that the saved frame accepted the frozen weight. FRAME means it evaluated the strength independently.

On hardware try small pans across sunlit foliage and neutral surfaces, then move into shade and warm indoor light. Check preview stability and compare the last settled view to the JPEG and paired DNG. Repeat with manual white balance as a control.
