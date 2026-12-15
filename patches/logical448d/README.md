# M9Cam 4.48D logical RAW test

This opt-in test runs only while the diagnostic screen is open on Android 12 or later. The main camera retains the 4.48C physical switching, lens lock and existing renderers. There is no preference to persist. The trial uses a plain preview and discards test images in memory.

## On the phone

1. Open Settings → Advanced → Diagnostics and comparisons → Logical RAW test. Aim at a distant, detailed subject in good light.
2. Pinch or drag through the range and back. Tap an optical stop to request its focal ratio. Check RAW tests the current ratio.
3. Tap Test all lenses and wait for the count. The readout shows requested focal length and the active preview ID. Each result pairs the target in mm with the RAW source ID. An exclamation mark means the check failed.
4. Tap the camera number to try the next logical camera if available. Tap Done and Share recent logs.

## Evidence

Search the exported log for M9LOGICAL448D. Group by run, logical and session. Each logical camera uses one Camera2 session with a TextureView and the complete multi-resolution RAW_SENSOR group. A request changes zoom within that session. Sensor width and physical focal length provide approximate full-frame equivalents. The driver can use different switchover points, particularly in low light or at close range. Check the reported range and any unreachable stops when reading the count.

A MATCH requires a valid RAW plane layout, the intended reader ID, matching active IDs, reported zoom and physical focal length within 2%, matching image and member timestamps, exposure, ISO and the presence of basic sensor calibration fields. Missing physical metadata is inconclusive. The parent timestamp is logged separately because it may differ from the physical timestamp. These checks establish routing evidence only. Inspect raw, preview, still, metadataIds, requested, size and verdict for each step.

firstTextureMs measures the first matched TextureView update for the requested member and zoom. maxTextureGapMs includes still captures across the session. Neither measures end-to-end display latency in the rendered viewfinder. Repeat the sweep in each direction before deciding whether to integrate a route.
