# M9Cam 4.57 · M10-R Auto and Live zoom

This build adds the 4.48L Live zoom changes to the verified 4.56 M10-R preview and capture pipeline. Reconstruct 4.48K before the white balance stages because 4.49 verifies that exact parent. The 4.57 stage then applies the same seven Java source and test files as 4.48L. Only the Gradle version and output filename differ from that patch.

The changes apply to **Logical RAW test → Live zoom**. The normal viewfinder still switches independent cameras. The lens selection rules, RAW evidence checks, per-lens resolution memory, autofocus commands, image writers and renderers are unchanged.

## Phone check

1. In Settings → Advanced → Diagnostics and comparisons → Logical RAW test, select the same logical camera as before (camera 0 for the comparison run). Start Live zoom.
2. Keep a stationary object near the edge of the picture. Start at 72 mm, drag slowly through the longest optical stop and then quickly to 7–8×. Reverse through the stop. Repeat from 24 mm. Look for a single wider frame, a sudden increase in magnification before the lens changes or a pause on the way back. Tap the 72 and 99 mm stops separately to measure fixed jumps.
3. Let each telephoto settle and tap Check RAW on each. Repeat one rapid reversal and try Lock lens, then Unlock. The checks do not save a photograph. Exit and reopen Live zoom to check that the view resets.
4. Save the recording and use Share recent logs before leaving the app. A separate normal-camera test can still use the 4.48K focus and resolution diagnostics.

## What changed

The two camera textures keep their orientation and aspect fit. The parent crops the centred viewport and orders its two children in one draw. This keeps the first incoming draw independent of a later camera buffer applying another texture matrix. The shorter lens releases the remaining crop over at most 64 ms.

During a switch to the isolated camera, a late logical frame can already contain part of the requested zoom. A small history matches its reported ratio to the outgoing texture by visit and exact timestamp. Only the current logical buffer can adjust the preview crop. This information cannot select a lens, arm Check RAW or establish a physical capture.

Optical crossings bypass the pending crop timer. Between crossings, ordinary logical requests follow the measured texture cadence, bounded to 16–33 ms. The UI still follows each input. Fast override and isolated view changes keep their earlier cadence. No speculative camera requests are issued.

## Reading the evidence

Group M9PHYSICAL448L by run, open, session and visit. Use routeDraw to compare time from boundary input to the first accepted texture. The additional crossingToIssueMs, issueToFirstStartMs and issueToFirstResultMs fields describe the first request and callbacks for that visit. These intervals overlap. A first callback may precede a usable frame, especially on return. Negative callback values mean the observation was unavailable.

outgoingCrop identifies a late crop correction. uiHandoff records the selected field on the UI thread. layerCommit records the parent draw, texture timestamp and frame submission. A commit can be superseded on reversal. A frame submitted for display still needs visual confirmation in the recording. Compare fixed stops separately from drags and keep the physical RAW checks separate from preview timing.
