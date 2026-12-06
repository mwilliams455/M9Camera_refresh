# M10-R head search during a 50 MP save

The automatic subject tracker can run a second detector over the whole frame after it has already checked facial landmarks. This build spaces out that additional search during a 50 MP M10-R save when the current frame confirms the same tracked face near the centre. It continues checking landmarks and updating focus. Acquisition and recovery use the ordinary search cadence.

## Measure the change on a phone

1. Select **M10-R**, **50 MP**, **Single** drive and **DNG + JPEG**. Use **Photo**, **Continuous Picture** AF and **Wide**. Enable **Focus tracking**, **Subject-aware tracking** and **Automatic human Eye AF**. Turn **Cat / Dog AF** off for this test.
2. Open **Settings → Advanced → Diagnostics → 50 MP tracking cadence benchmark** and choose **Use next photo**.
3. Centre one well-lit face, large enough for the tracking bracket to settle. Take **one** photograph. Keep the face visible and the camera open during the comparison. Small head movements are fine. The viewfinder stays live.
4. When the run finishes, choose **Share last report** in the same menu. A report with too few eligible searches is inconclusive. A separate observation with the person turning away and returning can check how the bracket behaves on loss and reacquisition.

## Interpret the comparison

Both conditions replay the same captured sensor samples and settings with the normal detector and Camera2 viewfinder running. The baseline runs the previous full-scene search schedule. The candidate uses the new schedule. Each pair submits two saves 1.55 seconds apart with concurrent DNG writing enabled. Two warm-up pairs precede eight measured pairs. The first four use baseline, candidate, candidate, baseline. The last four reverse that order.

Use the per-window counters to confirm that a save was active, a head search was eligible for deferral, the candidate actually skipped searches and the detector continued running. Compare time from the second queue submission to the second published JPEG in each balanced block. The time to both published DNGs starts at the first queue submission.

For each replay the app checks the sensor samples against the source, then compares JPEG image data, normalized EXIF, DNG preview and DNG colour profile with the first replay. The phone report measures save latency and scheduling. A moving-subject test is needed to judge focus on subsequent physical exposures.
