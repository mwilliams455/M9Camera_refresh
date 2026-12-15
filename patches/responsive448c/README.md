# M9Cam 4.48C responsive zoom

This trial follows 4.48B. A continuous pinch, wheel or slider drag can request a new camera after 120 ms on one destination. It needs two additional forward movements, covering at least 2% of the first requested ratio on that lens. A retreat of more than 0.5% from the furthest point cancels the shortcut for that destination. A new target or camera generation starts a fresh measurement.

For uncertain movement the existing 160 ms idle and 400 ms continuous limits still apply. Release commits immediately. Returning to the current lens discards a pending switch. Direct taps, lens lock, the previous-frame guard, the 100 ms confirmed close and the 250 ms fallback are unchanged.

## Diagnostics

The shared recent log includes a matched camera and GL texture timestamp in either callback order, plus the advertised logical RAW streams. A GL draw measures submission to the renderer. Screen presentation needs a separate measurement. An advertised RAW stream still requires a capture test to establish the source lens.

Match the token across M9LENS448, M9LENS448B and M9LENS448C entries. For drags, add heldMs to firstResultMs or firstDrawMs to include the wait before the physical switch. A directed flag records the motion test at commit. The release flag can override that timer. The total unlockMs includes afCancelMs for a one-shot focus cancellation and idleRepeatMs for resuming repeating preview. A value of -1 means that step did not run. The commands and exposure settings remain unchanged.

## Xiaomi 15 Ultra comparison

1. Tap 24 → 72 → 24 → 72 mm with a pause between each change.
2. Drag slowly through 15, 24 and 72 mm. Then reverse over 24 mm rapidly without lifting your finger. Try both the wheel and pinch.
3. Take a RAW + JPEG photo after switching. Check focus and the selected lens, including with lens lock on.
4. Export the recent log. Check for firstDrawMs or drawUnmatched, scanned, and both focus timings. Separate direct taps from drags and confirmed closes from fallback waits.
