# M10-R viewfinder benchmark

Select M10-R, 50 MP, Single drive and DNG + JPEG. Open **Settings → Advanced → Diagnostics → 50 MP viewfinder benchmark** and select **Use next photo**. Take one photograph and leave the app open. The image in the viewfinder freezes and resumes several times during the comparison. Use **Share last report** when it finishes.

The app saves the source photograph normally. It replays the same captured RAW and settings throughout the test. Each pair submits two saves 1.55 seconds apart with concurrent DNG writing enabled. The camera stops its repeating preview request for the paused condition and resumes it for the live condition. The report includes preview frame counts in both conditions.

After two warm-up pairs, the app measures four live and four paused pairs. The first four are live, paused, paused, live. The next four reverse that order. Each pair starts with five seconds of observation before submitting either save. Compare the observation and save intervals separately. Compare live and paused within each four-pair block to account for changes in speed as the phone warms up.

- First-shot render time measures processing from the beginning to the end of the first RAW render.
- Time to the second JPEG starts when the second replay enters the queue. Time to both DNGs starts when the first replay enters the queue.
- Thread CPU measurements use the kernel clock tick rate. The report matches threads by ID and start time, ranks them by CPU consumption, and gives process CPU for the whole interval. Native workers that start and exit between samples can contribute to process CPU without appearing by name.
- Each output is checked against the source sensor samples and the first replay's JPEG image data, normalized EXIF, DNG preview and colour profile. The benchmark stops if a comparison fails.

This experiment measures the combined cost of keeping the Camera2 preview stream and its consumers active. Per-thread timings can help identify which consumers account for a difference. The existing **50 MP save benchmark** still compares serial and concurrent DNG writing.
