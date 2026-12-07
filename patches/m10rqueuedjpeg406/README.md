# M10-R queued JPEG saving

4.06 can write a finished 50 MP M10-R JPEG while the next 50 MP M10-R JPEG-producing RAW renders. It checks the next job already accepted by the primary queue and uses the existing bounded writer only when it is idle. The optimization applies to JPEG and DNG + JPEG. The camera retains capture order for publication, per-shot settings and its existing limit on full-resolution saves.

The 4.05 comparison remains available in Settings → Advanced → Diagnostics → 50 MP JPEG overlap benchmark. That option replays a captured RAW using both schedules. Normal shooting selects its schedule automatically.
