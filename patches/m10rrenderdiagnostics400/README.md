# M10-R repeated-render diagnostics

With M10-R selected, set 50 MP, DNG + JPG and Single drive. In Settings → Advanced → Diagnostics → **50 MP save benchmark**, tap **Use next photo** and take one shot. Keep the viewfinder open until the benchmark finishes, including the one-minute rest. **Share last report** exports the JSON.

The benchmark retains the source photograph and its capture settings. It runs the same two warm-up pairs and eight counterbalanced measured pairs as 3.99. It then leaves the render and DNG queues idle for one minute and repeats a serial pair from the same RAW in the same process. Every replay is checked against the source RAW and the first replay's JPEG, DNG review and photographic profile. The recovery pair is reported separately from both scheduling medians.

Start the comparison with the first shot of each serial pair. Its render can be timed without a preceding DNG competing for the worker. Compare the last measured serial first shot with the recovery first shot to see how much speed returns after the rest.

| Measurement | Interpretation |
| --- | --- |
| Elapsed time and CPU time | The calling thread accounts for its own execution. Process CPU includes native helpers, the viewfinder, and any concurrent DNG writer. |
| CPU frequency policy | When the kernel exposes them, clock limits, instantaneous frequencies and cumulative time at each frequency describe the policy shared by a group of cores. |
| Memory and garbage collection | Compare live Java/native allocations, resident memory and cumulative collection time across equivalent points in each pair. |
| Thermal readings | Battery temperature, Android thermal severity and thermal headroom provide context. Some devices omit readings. |
| Output verification | The app reports verification separately from rendering and writing. A comparison failure stops the run. |

The device model string is the value supplied by Android. On a device with a spoofed identity, record the physical handset separately when interpreting the report.
