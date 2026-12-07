# M10-R JPEG overlap benchmark

Version 4.05 adds an optional comparison for two 50 MP M10-R colour captures. The current schedule encodes the first JPEG on the render worker. The experimental schedule lets the existing bounded DNG writer publish that JPEG while the render worker processes the second RAW. Both schedules use the same renderer, JPEG encoder, DNG writer and capture settings. The experiment runs only when selected in Diagnostics.

## Run on the phone

Select M10-R, 50 MP, Single drive and DNG + JPEG. In Settings → Advanced → Diagnostics, open **50 MP JPEG overlap benchmark**, choose **Use next photo**, and take one photo of any scene. Keep the viewfinder open until the report is ready. The replay includes two warm-up pairs, eight measured pairs and a control pair after a one-minute rest. Open the same diagnostic and choose **Share last report** to export the JSON.

The second save enters the queue 1.55 seconds after the first. The report measures each JPEG from its own submission and both DNGs from the first submission. It records the time the first JPEG encoder actually overlaps the second render, the worker used, and sampled process memory and system memory availability for each pair. Each replay compares JPEG image data and normalized EXIF, the DNG sensor samples, embedded preview, look and calibration.
