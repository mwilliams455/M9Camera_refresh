# 4.79 — more photos can wait, and they finish after you leave the app (QUEUEMEM479, QUEUEKEEP479)

On top of the verified 4.78 source (`4.78-m9-dng-tag-once`). Rendering is unchanged: no
image changes, so no golden render moves.

## What changes for the photographer

- **More shots before "Photos are still processing".** Until 4.78, M9, M10-R and Monochrom
  held at most 3 photographs between the shutter and a finished save (2 at 50 MP). From 4.79
  those limits are the minimum. Above it, another photograph is accepted while the phone has
  the free memory for it, up to 8 (6 at 50 MP).
- **Leaving the app no longer risks waiting photos.** While any accepted photograph is still
  saving, the existing "N photos saving" notification becomes a foreground-service notification.
  Android then keeps the app running after you switch away or turn the screen off. When the last
  photo has saved, the service stops and the notification behaves as before: it disappears, or it
  shows the save issues.

## Limits

- **Photos do not render faster.** A 50 MP photo still takes about 6.5–9 s, so the 5th photo
  of a quick burst is ready about 40 s after the 1st.
- **The shutter still pauses** about 0.8–1.6 s per press while the camera hands over the RAW.
- **The memory reserve is an estimate:** ten RAW copies, about 1 GB at 50 MP, for one render's
  working images plus one DNG write. Each sidecar records the memory at enqueue, render start
  and render end (`queueMemory479`), so the reserve can be checked against real renders.
- **Android or the phone maker can still stop the app.** Some phones (including Xiaomi's
  HyperOS battery manager) close apps when they are swiped away from recents, even with a
  foreground service. Android 14 allows a short service about 3 minutes. Android 15+ allows
  media processing 6 hours a day.
- **If the app is already in the background when the first photo starts saving**, Android can
  refuse to start the service. Android allows a start a few seconds after leaving the app, and
  the RAW arrives within about 1.6 s. A refusal is recorded (`keepAlive.refused`), and the
  photographs keep saving as before.

## The change

**Admission (`capture/RawCaptureBudget`)**

- `admits(held, sites, availBytes, thresholdBytes, lowMemory)` is the whole rule, without
  Android:
  - Below the 3.81 limit (3, or 2 above 16.8 MP) a photograph is always admitted.
  - Above it, it is admitted only when all of these hold:
    - the stream size is known;
    - fewer photographs are held than the cap (8, or 6 above 16.8 MP);
    - Android is not in its low-memory state;
    - `availMem − one RAW ≥ Android's threshold + 10 RAW copies`.
- `mayAdmit(held)` reads `ActivityManager.MemoryInfo` only above the minimum. If memory cannot
  be read, it keeps the minimum.
- `M9PrimaryRenderQueue.preflightCaptureAdmission()` (M9 and M10-R) and
  `MonoSaveQueue.preflightCaptureAdmission()` now call `mayAdmit` in place of the fixed limit.
- The render executors offer `QUEUE_CAPACITY` (7) waiting places, so the executor's own
  full-queue rejection stays behind the preflight as a safety net.
  `M10RDngHandoffTest.aRejectedFollowerCannotLeaveAQueueRegistrationOrCaptureSlot` fills all 7
  places to reach that rejection, where it used to fill 2.
- The DNG stage is unchanged: at 50 MP, one DNG writes at a time, and a second one is written on
  the render worker.

**Keep-alive (`capture/PhotoSaveService`)**

- `M9SaveStatus` already counts every photograph from shutter to finished save, for M9, M10-R
  and Monochrom. `M9SaveFeedback` already shows that count in the "N photos saving"
  notification. Monochrom now initialises that notification too.
- While the count is above zero, `M9SaveFeedback` hands the notification to
  `PhotoSaveService.hold`:
  - The first call starts the service.
  - `onStartCommand` calls `startForeground` with that notification: media processing on
    Android 15+, a short service on Android 14, untyped below.
  - It also takes a partial wake lock (10-minute limit, renewed on each new save) so renders
    continue with the screen off.
- At zero, `release()` leaves the foreground with the notification detached, and
  `M9SaveFeedback` updates or removes it as before.
- If the count reached zero while Android was still starting the service, the service still
  calls `startForeground` (Android requires it). It then removes that stale notification and
  redraws the current one.
- `onTimeout` (Android 14 and 15) stops the service.
- The manifest adds `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_MEDIA_PROCESSING` and the
  service (not exported, `mediaProcessing|shortService`).
- `CameraFragment`'s processing callbacks no longer touch the camera screen's views after it
  has been destroyed. A photograph that finishes after you leave the app calls them with no
  screen.

**Sidecars**

- **M9:** `queueMemory479` in the renderer diagnostics.
- **Monochrom:** `queueMemory479` in the diagnostics, when Monochrom diagnostics are on.
- **M10-R:** `queueMemory479` and `keepAlive479` in the timing sidecar.

Each memory record holds:

- `held`, `minimum`, `cap`;
- `availMb`, `thresholdMb`, `lowMemory`, `totalMb`;
- `nativeHeapMb`, `VmRSSMb`, `VmHWMMb`;
- the last admission decision, and admitted/refused counts.

## Checks

- `RawCaptureBudgetTest` (8):
  - the 3.81 cases are unchanged;
  - the minimum is admitted without memory;
  - free memory admits up to each cap;
  - the edge byte of the reserve;
  - low memory refuses;
  - unreadable memory keeps the minimum.
- `PhotoSaveService479Test` (4, Robolectric, Android 15):
  - foreground with the save notification and a held wake lock;
  - stop with the notification kept;
  - a start after the count reached zero removes the stale notification and redraws;
  - timeout stops.
- `M10RDngHandoffTest` (28), `M10RRawSaveTest`, `M9SaveReasonTest`, `DeferredRaw448JTest`,
  `SessionRaw448KTest`, `StillRawResolutionTest`: pass.
- APK manifest: the service has type `0x2800` (media processing | short service), and the two
  permissions are present. The dex holds the 4.79 markers (`patches/exactperf1a/package.py`).

Not checked on a phone yet:

- how many 50 MP photos the 15 Ultra admits;
- that photos finish after leaving the app;
- how HyperOS treats the service when the app is swiped away.
