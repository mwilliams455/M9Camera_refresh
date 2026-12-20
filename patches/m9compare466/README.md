# M9Cam 4.66 • one RAW, three JPEGs

Experimental build based on 4.65 (27479 for this installer). Select M9 colour, Auto WB, flash off and JPEG or RAW + JPEG. Use a single shot. For a clean comparison start with Standard colour saturation and contrast and Tungsten Guard off. The build uses the chosen settings for every member of the set.

| Filename suffix | White | Colour |
|---|---|---|
| A_Current | The current M9 scene decision | Kodak conversion plus historical chart correction |
| B_WB_Chart | Single-frame projection through the native calibration and M9 Auto | Same colour as A |
| C_WB_NoChart | Identical white object to B | Same Kodak conversion, historical multiplier omitted |

The files retain one capture stem. Sort by filename. Compare A with B for white balance and B with C for the chart correction. A paired DNG uses the ordinary stem and current profile. RAW-only, manual white settings, detected flash exposures and other renderers keep normal output. The preview stays on the current path.

If the projected white lacks support the filenames use B_Fallback_Chart and C_Fallback_NoChart. Both use A's white. The latter comparison still isolates the chart correction. An available primary JSON report includes renderer.m9Compare466 with the decision, frame, estimates and companion results. The build does not train or apply an experimental persistent gain.

The original render is encoded first. The render worker runs each extra sequentially, waits for its EXIF publication and clears the thread-local overrides before normal primary completion and any DNG handoff. One shutter can take substantially longer to save and uses space for three full JPEGs. These are separate publications. If storage fails, some files may already exist.

See [the research branch](https://github.com/mwilliams455/M9Camera_refresh/tree/research/m9-native-auto/research/m9-native-auto) for FIX.md and VALIDATION.md. This experiment uses the projected M9 estimate whenever supported in M9 Auto, including outdoors. The release decision about lamp routing and any calibration changes remains open.

The source stage verifies the 4.65 inventory, literal edits to two caller files and Gradle, the transfer patch, and the scoped candidate. Packaging rechecks the resolved files and DEX markers. Nine JVM tests cover projection, the firmware limit, white sharing, names, chart isolation and restoration after failure.
