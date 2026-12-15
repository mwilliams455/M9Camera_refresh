# 4.48G · Interactive shared-session zoom

Open Settings → Advanced → Diagnostics and comparisons → Logical RAW test. Select a camera using the top right menu, then tap **Live zoom**. Camera 0 passed both of the Xiaomi 15 Ultra 4.48F full-session tests. No device identity or camera number is built into the feature.

The test connects one logical preview and one standard RAW reader for each eligible physical lens. Once live, the slider, pinch gesture, focal stops, lens lock and individual checks share this configuration. **Exit live** restores the 4.48F diagnostic controls. **Done** closes the diagnostic. Ordinary shooting keeps the existing lens switching, lock preference and rendering pipelines. No live-test images or camera preferences are saved.

## Try it

1. In good light, point at a detailed scene with a clear foreground edge. Slowly zoom from the widest lens to beyond the longest lens and back, then reverse quickly. Watch for pauses, jumps in framing and brightness changes. Do one sweep without pressing any other buttons.
2. Tap each lens label and compare the requested framing to the highlighted physical lens. The 99 mm label still requests its nominal field of view. If the phone stays on a shorter lens, note the warning and slide farther until the periscope becomes active.
3. Tap **Check RAW** once the desired lens settles. Verify checks on the wide and periscope lenses. Each check takes one unsaved RAW exposure from the confirmed active reader. Zooming alone never takes a shot.
4. At 1× tap **Lock lens** and zoom past a switching point. The test holds that camera request and magnifies the live view with a centred crop. The lower limit is the framing at lock time. A RAW check verifies the underlying sensor at the held zoom. **Unlock** hands the displayed zoom back to the logical camera.
5. Tap **Exit live**, **Done**, then **Share recent logs**. A screen recording helps assess visible continuity.

## Evidence and fallback

Filter by M9PHYSICAL448G, logical camera, open, session and pass=LIVE. Look for one liveStart, then liveSwitch, liveSettled, liveCheck, shot and liveSummary. The session number should remain fixed until exit. requestToDrawMs measures the age of a request for that displayed sample. firstMatchMs records the first matching draw in the settled sequence. gapMs measures the display interval. Separate the uninterrupted sweep from any manual RAW checks when evaluating pauses. sensorCrop is optional. Exposure and ISO are metadata from preview results.

The timestamp join accepts camera and display callbacks in either order. Older requests can explain a displayed transition while a newer request is in flight. Only a recent, stable match to the latest request can enable a check. Missing evidence, a stale tap, or an exact native stop supplied by a different lens cannot authorise a RAW check. Confirm the delivered reader, exposure, calibration, timestamps and reported lens before accepting a match.

Missing standard RAW outputs keep the ordinary diagnostic available. A rejected shared configuration, a stalled stream, a lock violation or a failed RAW check returns to the basic diagnostic where possible. A lost device or permission ends the session. No trial is automatically enabled in the main viewfinder. A successful test does not establish matching saved JPEG or DNG framing.
