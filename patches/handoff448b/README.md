# M9Cam 4.48B zoom handoff

This stage follows 4.48A. It leaves the 100 ms confirmed close and 250 ms fallback intact. Native lens taps go straight to the existing scheduler. Still pinch, slider, hold and wheel drags keep only the latest cross-lens target. Returning to the current lens discards it. The preview and capture retain the last applied crop while the control shows the requested focal length.

A release commits immediately. While held, a transition becomes eligible after 160 ms without movement or 400 ms on one destination. If a new lens has just been configured, the next held change can wait for its first matched draw, up to 800 ms from configuration. Video and lens lock bypass the filter. Camera closure, cold restart, lens lock and reset invalidate the pending target.

## Xiaomi 15 Ultra comparison

1. With lens lock off, tap 24 → 72 → 24 → 72 mm with a pause between changes. The 4.48A reference averaged 267 ms to configuration and 621 ms to the first preview result for this sequence.
2. Reverse quickly over 72 mm in a single wheel drag or pinch, then land on each side. Hold a slow drag across the telephoto stops. Confirm the final lens and frame. Repeat with lens lock on.
3. Try a RAW + JPG exposure after switching, then repeat with a manual control. Export the recent log. A screen recording can show the visible pause.

## Reading the log

Match M9LENS448B and M9LENS448 records by token. The gesture's heldMs precedes the open cycle. firstDrawMs runs from the start of that cycle to the first GL submission with a matched session, texture and sensor timestamp. configToDrawMs starts at session configuration. Neither measures screen presentation. drawUnmatched records a superseded session or a two-second timeout.

resetMs, controlsMs and unlockMs divide the restore interval. callbackLagMs includes the time from the sensor timestamp to callback delivery. A value of -1 means the clocks could not be compared. These intervals can overlap.

The existing audit worker logs advertised logical membership and multi-resolution RAW_SENSOR outputs. It does not open additional devices, change physical RAW routing or infer support from the device name. An advertised stream still needs a capture test.
