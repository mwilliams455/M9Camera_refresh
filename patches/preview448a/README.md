# 4.48A preview startup

This stage applies to 4.48 (27450) and builds 4.48A (27451). The earlier 4.48 fingerprint and its reconstruction check remain in place.

- Keep the outgoing-device callback guard, 100 ms minimum, 250 ms fallback, rapid-switch behaviour and retry policy from 4.48.
- Reuse only exposure and sensitivity key descriptors from the matching RAW size scan. Validate their shape against the current characteristics and read the current values on every open. The existing AutoFix range calculations and order remain in place. Unavailable descriptors fall back to discovery.
- For still preview, record the device ID, session identity and settings immediately. Dispatch the inventory and readout diagnostics after the repeating request and settings restore. One worker with two queue slots publishes immutable evidence for its own session. If the user captures before completion or the worker is saturated, the diagnostic header reports pending, failed or unavailable. No photograph waits for inventory.
- During zoom-driven restore, keep the initial preview, one-shot AF commands and fully restored IDLE repeat. Coalesce only intermediate repeats from that callback for the same builder and session. Manual controls outside restore, video and burst submissions remain independent.

## Xiaomi 15 Ultra device comparison

With lens lock off, repeat 24 → 72 → 24 → 72 mm with a pause between taps. The 4.48 reference for these three changes was 309 ms to configuration and 741 ms to the first accepted result. Try the ultrawide and a fast sweep in both directions. Check manual settings and tap focus, then capture RAW + JPG immediately after a change. Repeat with lens lock on.

Match M9LENS448 and M9LENS448A records by token. Compare configuredMs and firstResultMs. configToSubmitMs ends when the initial repeating request returns. restoreMs measures control restoration and overlaps the wait for onCaptureStarted. submitToStartedMs and startedToResultMs are callback intervals. A missing callback yields -1. auditWorkerMs runs independently. A screen recording is needed to measure the visible interruption.
