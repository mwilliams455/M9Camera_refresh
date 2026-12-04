# M9Cam 3.85: wait for a camera Android does not offer

3.84 made startup survive a saved camera that Android no longer offers. With the Xiaomi 15 Ultra
full-resolution module installed, Android reports the front camera (ID 1) as an unknown device:
3.83 crashed on it, 3.84 skips it. One 3.84 launch on that phone still showed "Camera
unavailable. Tap Retry 12.5 MP to reconnect." about 3 seconds after launch, with a black preview.
A later 3.84 launch rendered a photograph, so the failure depends on the moment.

The screen recording shows what happened. The status line never showed "Opening 50 MP…", so
output setup failed before a RAW size was chosen and no camera device was opened. The first open
and its three quick retries (0.5 s, then 0.3, 0.6 and 1.2 s apart) all failed, and the app gave up.
"Retry 12.5 MP" could not help, because it runs the same failing setup again. One of the setup
failures (no characteristics or no stream configurations for the chosen camera) logged nothing.

## Changes

- **Every setup failure is named and logged.** Output setup records why it failed: no reachable
  camera, no characteristics, no stream configurations, or an exception. The log line also lists
  the camera that was asked for, the cameras M9Cam could reach, the saved camera list and
  Android's own list. With "Save diagnostic files" on, the failure message shows the same line.
- **A camera Android does not offer is waited for.** When setup finds no usable camera, M9Cam
  checks again 1, 2, 3, 4, 5 and 6 seconds apart (about 21 seconds in all), the same budget it
  already gives a camera device that dies. It also listens for Android's camera availability
  reports. When Android offers a camera again, M9Cam reopens 0.4 s later, collecting the burst
  of reports a restarted camera service sends. While it waits the status line shows "Waiting for
  camera…" and the shutter is held.
- **After the wait, Retry camera, not Retry 12.5 MP.** A failure before any RAW size was chosen
  shows "Camera unavailable. M9Cam reconnects when Android offers it again, or tap Retry camera."
  The status line offers "Retry camera". Tapping it opens the camera again and keeps the chosen
  RAW size. The availability listener stays on, so a camera that comes back later reopens without
  a tap. A failure after a RAW size was chosen still offers "Retry 12.5 MP", as in 3.84.
- **No crash on a characteristics lookup before any camera was chosen.** 3.84 keeps camera
  characteristics in a concurrent map, which rejects a null camera ID. Resuming after a launch
  that never reached a camera would have looked one up with a null ID. Those lookups now return
  nothing.

Photographs, the RAW stream and every renderer are unchanged.

## Verification

Run `python3 scripts/ci/prepare_385.py DEST` to reconstruct the app. `CameraReturnTest` covers:

- the camera list saved on the reporting phone (front 1, wide 2, ultra wide 3, tele 4 and 5) with
  camera 1 withdrawn: setup still opens camera 2;
- the same list with no camera reachable: setup reports it with every list;
- a camera without stream configurations: treated as missing;
- the six checks, their timing, and Retry camera after the last one;
- a camera reported by Android after the wait: one reopen, without a tap, and none for a camera
  Android was already offering;
- a check for an older open: dropped;
- Retry camera keeping the chosen RAW size, and Retry 12.5 MP after a failure that reached a RAW
  size;
- a characteristics lookup before any camera was chosen.

## Still needs a device

- Whether the failing 3.84 launch saw no camera at all or a setup error. The 3.85 log line, or the
  failure message with "Save diagnostic files" on, will say which.
- Whether Android reports cameras coming back on this phone. If it does not, M9Cam still checks
  for about 21 seconds and then offers Retry camera.
