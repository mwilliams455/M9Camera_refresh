# M10-R 50 MP tracking diagnostics

During a full-resolution save the tracker checks whether it can defer a full-scene head search. Version 4.04 records the first condition that requires the search to run. It uses the same tracking rules and 400 ms interval as 4.03.

## Run the comparison

Select M10-R, 50 MP, Single and DNG + JPEG. Use Photo mode, Continuous Picture AF and Wide, with Focus tracking, Subject-aware tracking and Automatic human Eye AF enabled. Turn Cat / Dog AF off for this comparison. In **Settings → Advanced → Diagnostics → 50 MP tracking cadence benchmark**, choose **Use next photo**. Centre one face, take one photograph, and keep the face in the live viewfinder while the benchmark replays the saves. Choose **Share last report** when it finishes.

## Read the result

The report totals the reasons separately for the full and reduced tracking schedules across the measured saves. Each unrestricted search contributes once, under the first failed check. Later checks may also have failed. Observation windows and warm-ups have separate counters. Eligible searches follow their existing schedule, including full searches that run when due.

If zero searches qualify for deferral, the reason counts still explain why the phone used the full schedule. A performance comparison requires enough eligible opportunities and actual deferrals. JPEG completion is measured from the second queue submission. Each replay also compares JPEG image data and normalized EXIF, DNG samples, embedded preview and calibration.
