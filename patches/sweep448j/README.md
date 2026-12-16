# M9Cam 4.48J · Zoom sweep

4.48I verified a full 4080 × 3072 RAW frame from the 99 mm camera at 4.13× twice on the Xiaomi 15 Ultra. Its normal camera also showed a separate problem. A rejected 8160 × 6144 vendor hint discarded the saved high-resolution setting and disabled fast lens reopening for later switches. This build separates those two findings.

## Live zoom on the phone

Open **Settings → Advanced → Diagnostics and comparisons → Logical RAW test**. Select **Camera 0** on the test phone and tap **Live zoom**. Use a well-lit scene with detail near the edges.

1. Start at 72 mm. Drag slowly through 99 mm to about 5× without tapping the longest stop. Pause for **RAW ready**. Tap **Check RAW**. The 99 mm sensor should be active, and the physical RAW check should pass.
2. Drag back to 72 mm. Pause and check RAW again. The shorter telephoto should be active. Cross the boundary quickly in both directions a few times. Finish above 99 mm and repeat the check. Watch for freezes, an unexpected jump in framing or a stale lens label.
3. Optionally lock the lens, zoom farther in, unlock and drag back. A lock keeps its original hardware framing and crops only the view.

The test takes no saved photos. At magnifications above the native stop it validates the uncropped physical RAW buffer. The display receives the extra magnification. The regular viewfinder still opens individual cameras. This build leaves rendering and the automatic calibration sweep unchanged.

## Normal camera

Open 99 mm first. A preference erased by an older build cannot be inferred. If necessary tap the resolution control on this lens to request 50M. If it opens, take one RAW photo to confirm the delivered size, then switch to 72 mm and back. If 50M is rejected, let it recover. Repeated manual retries are unnecessary. Compare the same switches with 12.5M selected. Save the recent log after testing.

## Expected behaviour and logs

- **M9PHYSICAL448J** records the selected route and a visit number. A drag across the longest reachable optical stop now requests the same physical member as a tap. Each return across the boundary starts a new visit. Results and texture matches from an earlier visit cannot authorise a check or change the selected surface.
- **UNIT** targets the bound member at 1×. Once active, a continuous sweep on that member reuses its repeating request and updates only the view crop. The crop, physical lens, timestamp and texture must still agree for each displayed sample. Other routes retain their request controls. Unsupported routes fall back in a bounded sequence.
- **routeDraw** measures from boundary input to the first matched draw in that visit. Check **liveSwitch** for lens identity, **liveSettled** for stability and **independentRaw** for the physical result. The parent ratio can differ by design. **viewUpdates** counts view-only inputs and **submissions** counts repeating request attempts. Neither establishes visual smoothness on its own.
- **M9RAW448J** records deferred choices and restoration attempts. Only a previously confirmed high size qualifies. After a missing or rejected high size, startup stays on the standard size until a new public RAW map is available. Each eligible map gets at most one automatic attempt before a real high frame confirms the selection. An explicit switch to standard cancels it. Only a delivered RAW frame confirms 50M.
- **M9LENS448J** marks rejection of an optional vendor high-resolution trial with a standard fallback. The failed session still reopens conservatively. Future eligible switches retain their fast path. Ordinary session and device failures keep the existing backoff. Check **firstDrawMs**, **waitMs** and **Still RAW delivered** separately.
