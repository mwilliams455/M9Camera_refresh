# 4.48E · Physical RAW diagnostic

Open Settings → Advanced → Diagnostics and comparisons → Logical RAW test. The camera number opens a menu. Select a logical camera and aim at a detailed distant subject in daylight. Tap Test all lenses once and wait for the summary. Then select the next camera explicitly. Use Done and Share recent logs to export all results. On the Xiaomi 15 Ultra start with 0 and 6. Neither ID is hardcoded.

The main viewfinder, physical switching and lens lock are unchanged. This disposable diagnostic uses a plain logical preview. It creates no photos and writes no lens preferences. It uses public Camera2 IDs and standard RAW_SENSOR dimensions from the physical cameras. Exposure, shading, renderers and 50 MP processing remain outside this experiment.

## What a pass covers

- Check RAW tests the selected zoom with one fixed physical reader. Test all lenses starts with individual sessions, widest and longest first. A failed capture is isolated to its session. A device error stops that camera. Reopen or select a different camera manually.
- If both extreme lenses pass, the trial binds both RAW readers beside one unbound preview. It selects only one RAW target per exposure, moving from widest to longest and back without recreating that session. A rejected unequal-size pair can trigger a same-size comparison when both corresponding controls passed.
- If every member and the extreme pair pass, the full test binds all eligible members and visits the native stops in both directions. With two members, the pair is already the full set. The dash in the summary means a test did not run. A successful equal-size comparison never qualifies a failed extreme pair.
- Each step requires matched preview evidence and settled metadata before exposure. The returned buffer must agree with the bound ID, dimensions, physical result timestamp, actual focal length, basic calibration, ISO, exposure and reported preview and still IDs and zoom. Missing evidence is inconclusive. Close the reader on retirement, after the session closes. Ignore late callbacks by session and request identity.

## Reading the export

Filter by M9PHYSICAL448E. Group by run, logical, open, session and pass. Check bind, supported, configuredMs, firstTextureMs, submit, shot, metadataIds, outcome and complete. A missing support query is recorded as unknown when the API throws UnsupportedOperationException. A device error logs partial results and ends that run. No automatic camera fallback takes place.

A verifiedSet=true qualifies only the tested configuration for further work. Compare session gaps during preview separately from captures. Check real motion, manual exposure, crop and RAW rendering before any production integration. This version does not cache a successful route or enable it in ordinary shooting.
