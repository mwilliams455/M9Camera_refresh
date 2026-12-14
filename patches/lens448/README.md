# M9Cam 4.48 adaptive lens changes

Build directly on 4.46B (27448). The 4.48 installer uses 27450. No change to the default lens policy, lock, focal length mapping, crop, renderer, RAW selection, gallery or UI.

## Camera lifecycle

Only an idle zoom-driven change between different standalone still cameras is a candidate. CameraDevice.onClosed must identify the outgoing device by reference. The normal worker shutdown drains queued events, and a callback that never arrives cannot shorten the timer. The earliest open is 100 ms after resource cleanup. Mode changes, manual restarts, busy captures, retries, changes within 750 ms of cleanup and redirected opens keep the 250 ms wait. A token, generation or lifecycle mismatch discards the open. An early open that fails before the first accepted preview result disables acceleration on that controller. Existing retry and RAW recovery policies still own recovery.

Cache up to eight sets of parsed vendor dimensions per controller, scoped by logical ID, physical ID, format and the current public size list. Recheck support and rejected trials on every open. Clear on camera close or failure. No images, sessions or final resolution decisions are cached.

## Device check

Start with lens lock off and an idle preview. Tap 24, 72, 24 and 72 mm, waiting two seconds at each stop. Repeat with a fast sweep and reversal, then try lens lock and RAW + JPG. Also try pausing or opening the gallery during a change.

Share recent logs. Match M9LENS448 lines by token. The path, close, wait, setup, device open, session and cache timings distinguish the sources of delay. Compare configuredMs against the previous runLensSwitchCycle to onConfigured interval. firstResultMs measures the first accepted preview result, which precedes or follows display independently. Use a screen recording to measure a visible freeze. A same-sensor mode change should take the normal path. No simultaneous cameras or frame blending are introduced.
