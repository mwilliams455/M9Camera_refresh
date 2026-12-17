# M9Cam 3.71 JPEG and DNG burst processing

3.71 reduces work during consecutive JPEG and DNG saves. Each DNG still receives a profile built from that capture's colour matrix, gain, contrast and saturation settings. An index narrows the inverse tone-curve search. A small cache reuses the exact result for repeated 8-bit colours within that profile.

Normal captures record frame identity, timestamps and writer timings. Extended M9 colour diagnostics, unfiltered comparison DNG and RAW capture comparison B each enable seven additional whole-buffer SHA-256 measurements. The sidecar records which measurements were taken.

The `renderer.burstTiming371` object gives the render-worker start, DNG submission, DNG-worker start and DNG-worker end on the same monotonic clock. To measure a burst on a phone, select JPEG and DNG, leave extended diagnostics at their normal defaults, and take five photos in quick succession. Compare each shot's queue wait and processing time, and the elapsed time from the first render-worker start to the final DNG-worker end.

Source preparation compares every byte of the embedded tone and look tables with 3.70 across all 25 contrast and saturation combinations using synthetic capture parameters. The Android regression suite covers the default diagnostic behaviour, mismatched timestamps, buffer mutations and each forensic option.
