# M9Cam 4.48H · Native telephoto preview test

Open **Settings → Advanced → Diagnostics and comparisons → Logical RAW test**. Choose a logical rear camera (Camera 0 on the Xiaomi 15 Ultra test device) and tap **Live zoom**. The lower left button reads **Exit live** while the shared session is active. Ordinary shooting and the four renderers are unchanged. No diagnostic images are saved.

## What to try

1. In good light, tap the longest focal length. For the Xiaomi test, look for **99 mm active** at **4.13×**. The red label follows the confirmed sensor. **Direct** indicates the separate physical output. **Live** indicates that the logical camera is already supplying that lens. When **RAW ready** appears, tap **Check RAW**.
2. If **72 mm active · Native lens unavailable** appears, hold for a second, then slide slowly up toward 5×. Record where the longest lens becomes active. Check RAW there.
3. At 1× tap **Lock lens**. Zoom beyond 3×, check that the 24 mm lens remains selected and tap **Check RAW**. Tap **Unlock**. Locking only magnifies the view, and a check samples the sensor at its hardware setting.
4. Switch to another app and back. Confirm the same logical camera, zoom and **Exit live** button. Try a slow zoom and a quick reversal. Share the recording and recent logs.

## What the test measures

The extra preview uses the longest reachable physical member when it shares the logical preview size and orientation and supplies an active array. The setup retains one logical preview and all eligible RAW readers. A rejected extra configuration retries the original live layout once. Requests at or above the native ratio additionally target the bound preview. The logical preview remains preferred when its active ID already matches. Otherwise the physical result must have the right focal length, a plausible centred crop and a timestamp matched to the physical texture. Only residual view magnification is applied above the stop. No jump to a guessed activation ratio is used.

Invalid or missing proof falls back to the logical preview. A shorter lens at or above the longest stop cannot enable lock or RAW verification. The ordinary MATCH verdict still requires agreement with the parent still ID. If only the independent physical preview and RAW evidence agree, the test records physicalPair separately and shows **Physical RAW verified**. Inspect the physical timestamp, actual focal length, exposure and zoom together. Verification establishes sensor identity, not pixel-exact viewfinder framing or rendered image quality.

The live control sends the first input immediately and coalesces subsequent updates at 16 ms intervals. Where advertised, Android zoom override is requested during rapid logical zoom and cleared after 100 ms of quiet. Only stable non-accelerated requests can authorise checks. Pause closes the camera. Returning within the same dialog restores the prior logical ID and hardware zoom with fresh evidence. A previous lock, preview-only magnification and pending captures are discarded.

Filter by M9PHYSICAL448H, open and session. Examine directBind, directRetry, directFallback, directView, liveSwitch, liveSettled, liveCheck, physicalPair, liveLock, liveUnlock, liveResume and liveSummary. Compare gapMs between matched texture updates with requestToDrawMs for the tagged request. With overrides, ratioInputMs uses an unambiguous matching input in recent history, or -1 when unknown. The live summary measures matched previews, while the closed line tracks logical texture updates separately. Neither represents screen compositing latency.
