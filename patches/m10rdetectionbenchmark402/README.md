# M10-R subject detection benchmark

This test measures how much the app’s subject and eye analysis contributes to the time it takes to save consecutive 50 MP photographs. The Camera2 viewfinder runs in both conditions. The app saves one photograph normally, then replays that photograph’s RAW, exposure, white balance and render settings for the entire comparison.

## Run on the phone

1. Select **M10-R**, **50 MP**, **Single** drive and **DNG + JPEG**. Use **Photo**, **Continuous Picture** autofocus and **Wide** focus area.
2. Use the subject detection mode you want to measure. For a pet, enable **Cat / Dog AF** and frame a cat or dog. Leave **Animal Eye AF** at its usual setting. For a person, use **Automatic human Eye AF** with **Cat / Dog AF** off. Both choices exercise automatic detection without a tap-to-track target.
3. Open **Settings → Advanced → Diagnostics → 50 MP subject detection benchmark** and select **Use next photo**. Take **one** photograph. Keep the camera open and pointed at the subject while the test runs.
4. Open the same benchmark and choose **Share last report**.

## Read the report

Two warm-up pairs precede eight measured pairs. Each pair records a five-second observation, then submits two saves 1.55 seconds apart with concurrent DNG writing enabled. The first four measured pairs use normal, suppressed, suppressed, normal detection. The last four reverse that order.

Each observation and replay records live preview frames and detector activity. Use the per-path dispatch and completion counts to identify which jobs ran. Elapsed time for overlapping detector jobs can exceed wall time. The report also gives process and thread CPU time. Missing activity in a normally configured arm limits what the run can attribute to the detector.

Compare **second submission to second JPEG** to measure the wait for the second finished photo. Compare **first submission to both DNGs** to measure when both RAW files finish. Both intervals start in the render queue. Tap-to-exposure latency and the time when the shutter next accepts a tap require a capture trace.

Each replay checks the original sensor sample fingerprint and compares JPEG image data, normalized EXIF, embedded DNG preview and DNG colour profile against the first replay. A mismatch identifies the affected pair and shot in the report.
