# M9Cam 4.94 · Less time between pressing the shutter and the exposure

Based on 4.93. Version code 27507. No new switches. Photos, RAWs and the viewfinder do not change.

## Where the time went

From 19 M10-R records of the test phone (Xiaomi 15 Ultra, main camera), 4.85 to 4.92:

| Step | Time |
|---|---|
| Press to the end of the focus wait | 72 to 116 ms |
| End of the focus wait to sending the request | 140 to 287 ms at 12 MP, 140 to 400 ms at 50 MP |
| Sending the request to the exposure | 87 to 163 ms, the phone's own time |

The 4.92 photo took 112 + 153 + 114 = 379 ms. The app was idle during the focus wait and only then built the
request and wrote its records, while nothing had been asked of the camera yet.

## The change (`SHUTTER494`)

1. **The request is built during the focus wait** (`prepareWhileFocusing494`). The focus request goes first, and the
   0.1 s limit already runs, so the wait does not get longer. When focus answers, the request is used only if nothing
   it depends on has changed (`stillInputs494`: camera, size, mode, rotation, flash, stabiliser, metering, touched
   subject, white balance). Otherwise it is built again, as before. If the early build fails, the shutter builds the
   request itself, as before.
2. **Still chosen when focus answers:** exposure and ISO, the focus setting, the settings snapshot, and M10-R Auto white.
3. **Records follow the request** (`afterRequest494`): the live-pair snapshot, meter timing, shutter trace, and M9's
   request record. The gyro set-up goes first, so it has the whole of the phone's own time to start. All of it runs
   on the camera thread, so it is done before any of the photo's callbacks. A record that fails is logged and cannot
   lose the photo.
4. **M10-R no longer writes M9's request record**, which it never stored. It keeps the remosaic choice.
5. **All three modes share one request builder** (`buildStill494`) in place of two copies.

Video, continuous shooting, dual sessions and manual focus keep the old order or build the request at the shutter.

The focus wait itself does not change. At 50 MP the phone's answers arrive about 430 ms late, so the 0.1 s limit
usually ends it. Whether it can be skipped when focus is already steady is for a later version to decide, from the
records below.

## Monochrom's quick preview

4.87's quick preview never appeared in Monochrom: its shutter did not report the start of the exposure
(`QuickPreview487.started`). It does now.

## In the photo's JSON

- `shutter494`, in every mode: milliseconds after the press for each step, the focus state at the press, how the
  focus wait ended (`focusHeld`, `timeLimit`, ...) and which request was used (`preparedWhileFocusing`,
  `rebuiltAfterChange`, `builtAtShutter`).
- `linearDngPublishing494`, Monochrom: how long each step of saving the RAW to shared storage took. Saving itself
  does not change; 4.92 took about 3 s more for the RAW than for the JPEG, and these times will show where.
- `quickPreview487`, now in Monochrom too.

## Tests

- `ShutterRequest494Test` runs the app's own shutter code from the press to the camera in all three modes. One request
  is built, before focus answers; it equals one built at the shutter; six kinds of change each rebuild it with the new
  value; failures of the early build or of a record never lose the photo; the quick preview starts once in every mode.
- `CaptureAudit494Test`: M9's request record says the same written later as written at once.
- `ShutterTiming494Test`, `M10RShutterTimes494Test`, `MonoDngPublishing494Test`: the records.
- Against 4.93, run through the same harness: identical requests and camera calls in 17 set-ups for each of the three modes, and an
  identical M9 request record.
- Four deliberate faults (always reuse, records first, a record failure that is fatal, never prepare) and the missing
  Monochrom report each fail these tests.

## Expected, not measured

Press to exposure from about 380 ms to about 250 ms at 50 MP. Only the phone can confirm it.
