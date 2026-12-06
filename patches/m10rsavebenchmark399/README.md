# M10-R 50 MP save benchmark

With M10-R selected, choose 50 MP, DNG + JPG and Single drive. In Settings, open Advanced, then **50 MP save benchmark** under Diagnostics. Select **Use next photo**, return to the viewfinder and take one photograph. Keep the viewfinder open for the run. The starting JPEG and DNG are saved normally. The replay uses that exposure's RAW, Camera2 result and request, orientation and frozen photographic settings.

The benchmark warms up each schedule once, then measures eight two-shot pairs in serial, overlap, overlap, serial, overlap, serial, serial, overlap order. It submits the second render 1,550 ms after starting the first submission and records the actual interval. The serial schedule keeps the DNG on the primary worker. The overlap schedule uses the same bounded writer handoff as ordinary 3.98 capture. Both schedules save real JPEGs and DNGs in the app cache. Each pair is removed after verification.

| Report field | Meaning |
| --- | --- |
| `submissionSpacingMs` | Elapsed time between the two render queue submissions |
| `secondJpegMs` | From the second submission until its JPEG is published |
| `bothDngsMs` | From the first submission until both DNGs are published |
| `overlapMs` | Time the first DNG writer and the second render actually ran concurrently |

The report records the individual trials, each schedule's medians and the phone's thermal status when available. These are queue-to-file measurements. Live tap, exposure and gallery indexing timings come from the ordinary capture sidecar.

After each pair finishes, the app checks the captured RAW sample hash, the saved DNG's RAW and embedded review, the DNG look and calibration data, and the JPEG image and photographic metadata. Generated file-write times can vary between replays. The run stops on a comparison failure. Open the same benchmark in Settings and select **Share last report** to export its JSON.
