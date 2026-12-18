# M9Cam 4.62 · M10-R Auto diagnostic

This test branch keeps 4.61 in control of the photo, preview and DNG. It runs Option C as a separate observation of each M10-R Auto still with a proven Camera2 source. The 4.60 and 4.61 observations remain available. No new requests, RAW captures, camera-specific factors, exposure controls, permissions or changes to the other rendering modes. The experimental local colour adjustment is excluded from this build.

## How to check a capture

Use the existing JSON export with M10-R, Auto WB and the main lens at native zoom. Let the preview settle for a few seconds. Take several stills of the two doors, including one with the bright kitchen and dark foreground both visible. Keep the original DNG and JSON together for each exposure. A genuinely pale blue object under a single lamp, the same object by a window and an ordinary daylight scene are useful controls. A stable shot can succeed on the first pass every time. A retry is never forced just for testing.

The production decision is still in rendererDiagnostics.m10rPhotoWhiteBalance. Read the separate rendererDiagnostics.m10rOptionC462 object for trial results. Its revision is M10R_OPTION_C462. The flags applied, controlsPixels, controlsPreview and controlsDngNeutral stay false. The diagnostic only observes M10-R Auto stills. If disabled or bypassed there may be no record.

| Field | Meaning |
|---|---|
| status | CANDIDATE or DECLINED for an evaluated shot. A skip or unavailable reason otherwise. |
| sensorTimestampNs, frameNumber | Physical capture identity after matching the RAW. |
| sourceScaleRGB, scaleActive | Option C's source-calibration row scales. Unity keeps the original camera matrices. |
| firstStatus, selectorStatus | Initial and final trial outcomes. |
| retryEligible, retryDecision | Only a small supported two-start ambiguity or cycle can progress to dense sampling. FIRST_PASS means the original candidate won without any retry. RECOVERED means the dense votes supplied a candidate. |
| retryAttempts, retryDensity | Number of dense passes and selected Bayer groups per cell side. Zero density means no dense vote was chosen. |
| phoneUnitGreenNeutral | Proposed physical sensor white normalised to green. Only present for a candidate. |
| targetKelvin, targetGainsRGB | Target selector output. This precedes the app's downstream white handling. |
| sourceKelvin, sourceDuv | Interpreted physical neutral using the trial source profile. |
| firstDurationNs, retryDurationNs, durationNs | Selector, retry including checks, and total diagnostic time. Excludes subsequent sidecar serialisation. |

## Scope and limits

The scale calculation reads the two Camera2 colour and calibration matrices, their illuminants, the source neutral and AWB controls. It supports the tested A and D65 pair with equal calibration transforms. There is no peer profile lookup in the calculation. Stream identity is checked separately. The programming interface supplies the 31-point locus already used in the renderer.

The RAW retry runs on the worker after the ordinary white has been chosen. It checks the physical shading map, shape, black and white levels, timestamp, frame number, and exact equality of sample counts, black-subtracted sums and near-white counts at the original density. Raw samples are read using an independent read-only view. The sparse stats use canonical channels while camera black levels and resampled shading gains use physical phases. No other frame can vote.

Two starts and all IR states must support an ambiguity within the narrow interval. Up to six densities (12, 16, 20, 24, 28 and 32) must produce at least two strictly converged solutions with consistent colour temperature and tint, mutually close physical neutrals and spatial support from the unclipped bright region. A veto leaves the trial declined. The chosen vote minimises total log-channel distance, preferring the denser layout on a tie. Results have no return path to the renderer.

Tests cover channel order, source isolation, automatic-only gating, pair support, disagreement and malformed layouts. Desktop replay separately checks the 2,762 comparison cases against the previous offline decisions. Performance and real capture behaviour still need handset measurements.
