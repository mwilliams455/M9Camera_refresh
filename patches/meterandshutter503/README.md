# M9Cam 5.03 · Monochrom on the M9's meter (test switch), fresh light readings for M10-R, and a pause at the press

Based on 5.02. Version code 27516. One new switch, off by default.

## 1. Monochrom on the M9's meter (`MONOM9METER503`), test switch

Monochrom settings, Advanced, Diagnostics and comparisons: **Meter like M9 mode (test)**, `pref_mono_m9_meter503`.

A real Monochrom shares the M9's meter: a centre-weighted average brought to one fixed level, by day and by night. The app's
Monochrom instead starts from the phone's own automatic exposure and lifts a dark scene by a small, limited amount. In the
test phone's dark window it exposed 1.4 stops less than M9 mode.

With the switch on, Auto in Monochrom uses M9 mode's weights and its range of -3 to +4.5 stops (`M9PlainMeter471`).
Monochrom's linear picture is a little brighter than M9's for the same exposure, so its level is its own. It was measured
from pairs of photos taken within 90 seconds of each other on the test phone (Xiaomi 15 Ultra, main camera), each read back
through its own contrast curve: the Monochrom level at the exposure where the M9 photo reaches the M9's level of 0.122.

| Pair | Monochrom level |
|---|---|
| Room, 24 Dec 00:39 | 0.137 |
| Morning, 24 Dec 08:43 | 0.137 |
| Morning, 23 Dec 09:44 | 0.144 |
| Dark window, 25 Dec 05:09 | 0.1375 |
| Very dark and noisy, 25 Dec 00:58 | 0.19, not used |
| 23 Dec 07:21, M9 meter not running | 0.120, not used |
| **`LEVEL`** | **0.137** |

Expected from the same photos: 0.45, 0.6 and 0.95 stops more than now in ordinary scenes, and 1.4 stops more in the dark window.

- The reading is taken from the viewfinder twice a second and smoothed as M9 mode's is (`M9MeterTiming1A`, an instance of
  its own). It is kept as an absolute exposure, so the phone's automatic exposure wandering in between does not move the photo.
- What the phone brightens after the sensor is counted once (`PHONEBOOST501`).
- Exposure compensation adds on top. Manual ISO or shutter, tripod and MOTION stay as they were. A tap still only
  brightens a dark subject, now counted from this meter's exposure.
- Without a reading for 1.5 s the app's own rule takes over until there is one.

**With the switch off, no photo changes.** Each photo's JSON then says what the meter would have done:
`monoPlacementAssist1D.m9Meter503.moreThanAppRuleEv`.

**Not verified on the phone:** that the viewfinder's average equals the finished photo's. Its median did, within about 0.03
stops, in three pairs.

## 2. M10-R: the photo's light reading is fresh (`FRESHREADING503`)

M10-R exposes a photo from the last viewfinder frame whose reading was confirmed. Frames drawn with an earlier frame's
result (at most 0.1 s old) did not confirm theirs. In the dark at 50 MP most frames are drawn that way, so a photo could
use a reading up to 1.2 s old: 0.95 s in the 5.02 photo, and 0.03 to 0.08 s in earlier ones. Those frames now confirm their
reading as well. Frames held back while a result is late still do not.

The photo's JSON has `drawnWith503`: `sameFrame`, `recentFrame` or `lateFrame`.

## 3. M9 and M10-R: the viewfinder pauses at the press (`VIEWFINDERPAUSE503`)

At 50 MP several viewfinder frames are queued at any moment, and the camera finishes them before it starts the photo. In the
5.02 photo of the dark window, 0.34 of the 0.35 s between press and exposure went that way. Monochrom has always cleared
that queue; it took 26 to 54 ms there, and its exposure started 33 to 60 ms after the request.

M9 and M10-R now clear it too, for a single photo with one camera. The viewfinder is asked for again directly behind the
photo. The camera may drop its order to hold the focus along with the queue, so:

| Focus at the press | Viewfinder | Order to hold the focus |
|---|---|---|
| Already right, no wait (`FOCUSSTEADY502`) | pauses | repeated in the photo itself, as in Monochrom |
| Waited, and the camera confirmed it | pauses | already carried out |
| No autofocus | pauses | none |
| Waited without an answer | keeps running, as in 5.02 | as in 5.02 |

It also keeps running in brackets and series, and while a RAW frame for spot white balance is in the queue. If the
camera refuses to clear it, the photo is taken as in 5.02. Monochrom's own path is unchanged.

The photo's JSON has `shutter494.viewfinderPause503`: `paused`, `failed` or the reason it kept running, and the steps
`viewfinderStopping`, `viewfinderStopped` and `viewfinderResumed`.

## Tests

- `MonoM9Meter503Test` goes from the viewfinder's pixels to the planned exposure: the level, the weights, clipping, the
  range, the phone's brightening, compensation, manual exposure, MOTION, a tap, gaps, a new session, the smoothing, and that a
  switch that is off changes nothing.
- `M10RFullResMeter484Test`: a reading from the frame before reaches the photo at once, with the 50 MP meter on or off.
- `ViewfinderPause503Test` runs the app's own shutter and checks what the camera is told, in which order, in each case above.
- `ShutterRequest494Test` and `FocusSteady502Test` expected a running viewfinder in M9 and M10-R. They now expect the pause.
- 34 deliberate faults in the three changes: each fails these tests.

## Expected, not measured

M9 in the dark at 50 MP: press to exposure about 0.35 s to about 0.1 s. In daylight the gain is some hundredths of a second.
