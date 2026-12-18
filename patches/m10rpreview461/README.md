# 4.61 · M10-R Auto preview timing

This diagnostic is based on 4.60. The same Auto white decision continues to control the colour cube, AWB label, at-press evidence and saved photo. The new filter observes the same selected vote and range-limited Camera2 fallback after the production calculation. It is isolated from the preview and photo paths. The comparison uses unit calibration scales. The experimental Option C translation and the spatial corrections remain offline. No sensor-specific constants, lens overrides, camera requests, image data or new permissions are involved.

## Field check

Use M10-R, Auto WB, the main lens at native zoom and the usual JSON sidecar export. Stay in the same camera session without changing settings. Give the preview a few seconds to settle. Take a static shot of the second doorway. Then move from the cooler light to the warm room and take a shot after about two seconds. Hold there for a further four seconds, then take one more. A brief pan away and back is useful to check response to a transient light change.

Keep the exposures separate. Match each JSON to the photo by name. A recent RAW measurement can also vote after a shot. The last displayed colour frame available at shutter press determines the end of the trace.

## How to read the evidence

Look under rendererDiagnostics.m10rPhotoWhiteBalance.display455.timing461 for probe M10R_PREVIEW461, revision 1, applied false and scale UNITY. The block is optional. Missing or stale display evidence, a manual shot or a failed diagnostic export cannot be treated as agreement. The existing CCT and grid records remain separate. The trace is attached to the at-press display snapshot. It holds at most 192 rows from a 12 s window, is cleared on a session or identity change, on a gap longer than 2.5 s or when the live path leaves Auto, and contains no pixels or camera objects.

- Rows represent colour-worker observations through the selected display frame. The GPU may reuse that frame for many draws. A render that aborts before the observer may leave a gap. Do not infer screen FPS from these data.
- Sensor and worker times are elapsed microseconds from the first retained row in each clock. The first and last absolute sensor timestamps are also present. Do not subtract across the two clock domains. Grid age and vote age use sensor time. A missing timestamp is encoded as -1. Stale or future votes do not qualify.
- newGrids counts distinct grid timestamps even when the estimator rejects the grid. Sources are GRID, RAW, REJECTED and NONE. Vote states distinguish FRESH, REPEAT, ABSENT, INVALID and STALE. A fresh vote is a valid input, which may still need confirmation. A rejected grid may leave a RAW route available.
- The columns string lists the order of the row array. R and B are neutral ratios normalised to green. Null means unavailable. The phone ratios are the actual range-limited fallback that reached the filter. Active means the production algorithm. Trial is diagnostic only. A change of white in the trial is a potential extra cube rebuild. No trial LUT is rendered.
- cubeUs records elapsed time inside the real colour cube render call. A value of -1 denotes reuse and -2 denotes no production white. The fallback render used for that case is outside this counter. Peak difference is the largest absolute log2 ratio change across R/G or B/G. The observer does not establish which white is correct.
- The original worker normally waits 250 ms when the current colour frame matches. At that cadence fresh estimates on each call should show little difference. Repeated valid votes and sparse votes can produce different results. Rapid changes in framing can favour the original filter. Test the recorded cadence before considering any display change.

## Checks

The production controller is unchanged. M10RPreviewTrial461Test repeats all twelve production controller tests on the candidate. M10RTemporal461Test adds twenty checks for confirmation and expiry, rejected or missing grids, sensor fallback, input and state isolation, immutable snapshots and bounded retention. The installer verifier checks identifiers in the signed DEX. The current-build workflow also runs the existing Android suites, native comparisons, golden renders and storage instrumentation.
