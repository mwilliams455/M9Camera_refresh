# M9Cam 4.48K · Zoom continuity

This experiment follows 4.48J. Its preview changes apply to **Logical RAW test → Live zoom**. The shooting viewfinder still switches independent cameras. It gets per-lens resolution memory for the open controller and more detailed timing around autofocus cancellation. All renderers and image writers keep the existing capture path.

## Phone checks

1. In **Settings → Advanced → Diagnostics and comparisons → Logical RAW test**, choose the logical camera used for 4.48J and start **Live zoom**. Keep a stationary object near a frame edge. Drag from the shorter telephoto through the longest optical stop and back, first slowly and then quickly. On the previous test phone the boundary was about 4.13×.
2. Watch the picture, focal-length label and highlighted lens. The slider follows the finger. The label follows the visible field. On a fast return the field can reach the longest lens's widest limit before the next lens is available. Wait for **RAW ready** above the stop and use **Check RAW**. Repeat after returning to the shorter lens. These checks save no photos.
3. In the **regular camera**, enable RAW saving. Open the longest lens, select **50M**, wait for preview and visit the shorter lens before taking a picture. Return to the longest lens. It should still show **50M** if the same public stream is available. Take a photo now. Check the actual DNG dimensions. Then switch to **12.5M** and make a few more lens changes. Check tap focus and continuous focus.
4. Export the recent log. A recording of the live sweep and the DNG from the normal camera cover different questions.

## Presentation and evidence

Live zoom uses a temporary centred crop of the visible surface during inward motion. The app compensates only for magnification that the current frame does not already supply. A logical surface falls back to its measured field 400 ms after the last movement if the hardware falls behind. The physical output uses its verified native field as its lower limit. On the return, logical frames that still identify the long member, lack identity, or are too narrow cannot take over the view or enable a RAW check. When the wider member arrives, the display releases any remaining crop over at most 90 ms. A change back to the physical surface cancels that release.

The preview has no authority over the image reader or RAW verification. Live checks still require the correct request generation, sensor identity, crop, texture timestamp and stable samples. Session and camera errors retain their existing bounded fallback. The outgoing surface may temporarily hold its last frame while the new surface starts. This does not reduce physical sensor startup time.

## Reading a run

- Group **M9PHYSICAL448K** by run, open, session and visit. **routeDraw** measures the first accepted frame. **heldReturns** counts rejected transitional frames on the return. Their exclusion makes 4.48K return times comparable with 4.48J's first confirmed wider lens, which could be later than its routeDraw. **uiHandoff** records when the UI applies the crop and active layer. Compare matchedZoom with uiZoom and crossingToDrawMs with crossingToUiMs. Screen presentation and visual continuity still require the recording.
- **M9RAW448K** records sessionRemember after an explicit setting configures a RAW surface. sessionRestore requires the same lens key and dimensions on a public stream map. A vendor-only hint cannot restore an unconfirmed choice. Switching down, rejection or a small frame delivered for the high request revokes it. Controller reset clears temporary choices. Only an actual high-resolution RAW buffer can create a persistent high-resolution preference. The previous recovery for previously confirmed settings remains separate.
- Match **M9LENS448K** to **M9LENS448C** by token. beforeTriggerMs measures the time up to entry into the one-shot command, triggerOnceMs measures the call itself and afterTriggerMs covers the remaining time before the cancellation interval ends. A missing interval is -1. The three parts divide afCancelMs. Restoration can overlap sensor startup and these values should not be added to firstDrawMs. The autofocus command order is unchanged.
