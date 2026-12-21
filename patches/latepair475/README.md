# M9Cam 4.75 · M9 colour exposure at 50 MP

Based on 4.74. The package is unchanged and the version code is 27488. At 50 MP, M9 Auto
exposure in M9 colour mode now uses the app's own live meter and tone placement, as it does at
12.5 MP. Photos at 12.5 MP, Monochrom photos and M10-R photos are unchanged.

## The problem

With the 50 MP RAW stream configured, the 15 Ultra reports each preview frame's capture result
0.27 to 0.46 s after the frame (12.5 MP: within 33 ms). Two live-view readings set M9 colour
exposure:

- The **M9 meter** (`M9PreviewMeter2D`): the plain centre-weighted meter, the backlight rule and
  the tracked-subject meter all read it.
- The **tone probe** (`M9PreviewEvidence2E`): it sets the ±0.5 EV tone placement.

Up to 4.74 both needed the result in hand to be within 150 ms of the frame being drawn. At 50 MP
that never happens, so neither reading ran. M9 Auto fell back to the phone's exposure, and the
4.69 to 4.74 exposure work (backlight rule, plain meter, subject lift) did nothing at 50 MP. The
7 December 18:47 50 MP sidecar shows it: result 0.30 s after the frame,
`rendered_meter_unavailable_or_stale`.

## What changed

**A late reading waits for its frame's own result** (`M9LatePair475`, `M9LATEPAIR475`).

- A reading is *late* when the result it was drawn with is more than 150 ms and at most 1 s
  older than the frame.
- Such a reading is measured as before, then held, until the frame's own result arrives (looked up by the
  frame's exact sensor time in `M9PreviewFrameHistory1A`).
- It is used only if that result matches what the reading was drawn with:
  - the same camera and mode;
  - the same manual controls, compensation and RAW boost;
  - the colour contract ready and held the same way;
  - exposure energy and reference exposure within 1%;
  - white balance gains within 1%.
- It is then published *exactly paired* with its own result. Every existing check (150 ms pair,
  1.2 s age, 1 s meter timing, 1 s tone freshness) applies unchanged.
- If the result differs (for example while the phone's exposure is still moving) or does not
  arrive within 1 s, the reading is dropped and counted.
- Up to four readings wait at a time. They are confirmed oldest first, so a published reading
  never goes back in time.

**12.5 MP is unchanged.** A reading paired within 150 ms is published at once, as before.

**The sidecar records it.** `m9AutoExposure2D` gains `latePair475`, with:

- readings waited, confirmed, dropped for a difference and expired, separately for meter and tone;
- the last lag;
- the last confirmation's age;
- the last difference.

The valid meter block gains `latePaired475`.

## Monochrom and M10-R

- **Monochrom** needs no change. Its meter takes results up to 1 s old and uses the newest. The one 50 MP
  Monochrom sidecar on record (5 December 08:56) has a valid placement reading and a live plan
  scale from meter timing.
- **M10-R** still treats a late draw as display only (3.92 design), so at 50 MP its live meter
  does not run. Fixing that touches the meter-grid matching and the shutter hand-off timing. It is
  a separate, larger change, not in 4.75.

## Limits

- Not yet run on the phone. It relies on the late results carrying the frame's exact sensor
  time, which the camera API promises and the 12.5 MP path already uses.
- At 50 MP the meter reacts about 0.3 to 0.5 s later than at 12.5 MP, because each reading
  waits for its own result.
- While the phone's exposure or white balance is changing, readings are dropped until it settles.
  M9 Auto holds its last decision meanwhile, as it does at 12.5 MP when readings go stale.

## Checks

New `M9LatePair475Test` (8):

- The pairing window is unchanged. Late means the frame is ahead of its result, by at most 1 s.
- The same exposure and white is the same drawing.
- Any change the probe depends on drops the reading.
- A reading waits for its own result, then counts as exactly paired.
- A changed exposure, or no answer within 1 s, drops it.
- Readings are confirmed oldest first and the queue is bounded.
- The history finds only the frame's own state.
- The live view confirms waiting readings before it uses them.

The full CI test list passes: 1570 tests, 0 failures, 0 skipped.

**Test JVM fix: a random failure that predates 4.75.** The first two full runs of 4.75 here
failed 16 tests in six classes, none of which 4.75 touches:

- `FocusTrackingLifecycleTest`
- `M10RTrackingPreviewTest`
- `M9RawHashDiagnosticTest`
- `GalleryPauseLifecycleTest`
- `HeadFrameTimingTest`
- `TrackingTraceSettingsTest`

All failed with Mockito's internal `AssertionError` in `MockUtil.getMockHandlerOrNull`. The cause:

- `M9LampWhite419Test` and `M9TungstenGuardTest` (since 4.19) create mocks with
  `MockMakers.SUBCLASS`, so the test JVM then holds two mock makers.
- An inline mock of an interface (such as `SurfaceHolder`) carries its interceptor through
  `MockAccess`. Both makers therefore return the same handler for it.
- But when the subclass maker is asked first, Mockito's consistency assert fires.
- Mockito keeps its makers in a map keyed by `Class` objects. Their order depends on identity
  hashes, so it changes from run to run.

A short run of the lamp test with two affected classes failed 2 of 5 times as it was, and passed
6 of 6 after the fix. The fix, in `app/build.gradle`, switches off assertions for that one
Mockito class only (`-da:org.mockito.internal.util.MockUtil`). No test is skipped and no test
assertion changes. The 4.74 CI run passed because it happened to get the safe order.

Golden render: not run here. 4.75 changes only the live view's metering, not the photo renderer
or the preview shader, so the CI golden render should reproduce all 4.74 pins.
