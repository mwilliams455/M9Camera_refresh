# M9Cam 4.55 · M10-R Auto white balance field test

This stage starts from the complete 4.54 daylight source fingerprint. Its new limits are app experiments. They do not represent measured Leica firmware constants.

## Auto colour

- Preview and photo use the same shade check on their own 22 × 16 sensor grid. On RAW the check excludes cells with near-clipped photosites and uses the available lens-shading map. The preview uses reconstructed linear cells after lens shading.
- Require a cool selector vote, a compact distribution across multiple quadrants, luminance detail on both axes, opposing channel errors and a plausible white in the physical camera profile. Taper the adjustment from 80% measured class weight to zero at 95% to preserve confident cool votes. Apply a bounded log-ratio shift only if the 4.54 daylight adjustment has not already applied. A textured blue object can still imitate cool lighting. Compare real shade with coloured surfaces during field testing.
- In a small interval down to EV100 2, require equivalent selector priors throughout the extension, strong measured support and agreement from both profile searches. For negative brightness controls, a shared warm two-position cycle can use one measured result when each channel is within 1/48 stop. Retain the profile and gain round-trip checks. Unsupported cases still use the existing fallback.
- Manual white, colour tables, metering, zoom and the other renderers are unchanged. The final JPEG and DNG continue to use the selected photo white.

## Display and diagnostics

Exposure compensation still invalidates sampling and exposure state. An EV-only change may retain the prior display LUT for up to 400 ms from its creation while the colour worker refreshes. The original accepted vote's 1.25 s hold limit remains in force. A change of session, camera or white balance still resets the estimate.

The M10-R Auto readout uses the displayed white rounded to 50 K when available. The shutter snapshot in `m10rPhotoWhiteBalance.display455` records a recent displayed red and blue neutral, estimated Kelvin when available, and the evidence and reason. This observation cannot determine the photo white. See `shade455`, `dimEdge455` and `cycle455` for the new decisions. A GL draw record cannot verify panel output.

Run the selected CI tests including M10RShade455Test. Check fixed-light EV changes and transitions between indoor light, shade, sky and foliage on a physical device. Compare the saved result and the preview before drawing conclusions from the label.
