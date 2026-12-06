# M10-R paired saves in 3.98

With JPEG + DNG selected, the primary render worker publishes the JPEG, prepares the DNG review image, releases the full-size bitmap and sets the exposure-specific DNG tags. It can then give the captured RAW buffer and its DNG look to the existing background writer. The next photograph can render while that writer saves the sensor data, embeds the look and publishes the first DNG. Each shot keeps its capture slot until its files have finished. The 50 MP budget remains two shots. If the background writer is busy, the primary worker can finish its DNG inline. A shared write turn prevents overlapping native DNG encodes whenever either frame is large. The writer releases that turn before look embedding and gallery callbacks.

## Compare two consecutive captures

Enable **Save diagnostic files** in M10-R, select 50 MP and JPEG + DNG, and take two photos about one second apart. Use the two matching `_M10R_PRIMARY.json` files from that pair. Each duration below starts at the recorded shutter dispatch unless otherwise indicated.

| Question | Field |
| --- | --- |
| When did this exposure start? | `timingMs.dispatchToExposureStart` |
| When could the shutter accept another shot? | `timingMs.dispatchToControllerGateOpen` |
| How long did this photograph wait for the render worker? | `timingMs.queueWait` |
| When were its JPEG and DNG published? | `timingMs.dispatchToJpegPublished` and `timingMs.dispatchToDngPublished` |
| Where did the DNG write run? | `dngExecution` reports `writer`, `render_fallback` or `render_only`. It is null when no write began. |

Both sidecars from the same boot use the same elapsed-realtime clock. When shot one's `dngExecution` is `writer` and shot two's `renderBeginElapsedNs` precedes shot one's `dngPublishedElapsedNs`, the second render began before the first DNG was published. To measure overlap with the actual DNG work, intersect its writer-start-to-publication interval with shot two's render interval, using `timingMs.render` for that interval's duration. The older `timingMs.workerTotal` includes elapsed time through final save completion even when the primary worker has already moved on.
