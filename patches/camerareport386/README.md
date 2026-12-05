# M9Cam 3.86: save a report when the camera does not start

3.85 waits for a camera Android does not offer. On the Xiaomi 15 Ultra with the full-resolution
module installed, the first 3.85 launch after installing it showed "Waiting for camera…" for at
least 17 seconds with a black preview. 3.84 had taken a photograph on the same phone 14 minutes
earlier, and the two failed 3.84 launches at 18:42 and 18:43 also came soon after an install. The
screenshot cannot say what Android offered during the wait.

The text log cannot say either. It is exported oldest first, 256 KB every 5 seconds while the app
is visible, so after a busy day it runs hours behind: the log sent with the 3.84 report ended at
06:32 that morning.

## Changes

- **A camera start report.** When a camera start fails at least once, M9Cam keeps a short record
  of it:
  - every failed setup: when, why, and what Android offered at that moment (its camera list, and
    for every listed, saved or usual camera ID 0 to 7 either the facing, whether it has stream
    configurations and its member cameras, or the error Android gave);
  - every camera availability report Android sent while M9Cam waited, including member cameras
    of a logical camera;
  - the phone model and firmware build, how long the phone had been on, and whether M9Cam holds
    the camera permission.
- **When it is saved.** With "Save diagnostic files" on, the report is saved to DCIM/PhotonCamera
  as `M9_CAMERA_START_<time>_<outcome>.json` when the camera opens after a failure (`opened`), when
  M9Cam stops checking (`gave_up`), or when the user leaves the camera (`left_while_waiting` or
  `left`). It is written again only when something new happened, at most four times per start. A
  start without a failure saves nothing. With diagnostic files off nothing is written to DCIM.
- **Nothing else changes.** The report only reads what Android already offers; it never opens a
  camera, and a failure to write it is ignored. Photographs, the RAW stream, the 3.85 wait and
  every renderer are unchanged.

## Verification

Run `python3 scripts/ci/prepare_386.py DEST` to reconstruct the app. `CameraStartReportTest` covers:

- a failed setup on the reporting phone's camera list with every camera withdrawn: the report names
  the error Android gave for each saved camera and probes the usual IDs as well;
- a clean start: nothing saved;
- a camera that comes back: one `opened` report with Android's availability reports in order, and
  nothing more for later sessions or for leaving;
- the end of the wait: a `gave_up` report, then a `left` report holding only what Android reported
  after it;
- leaving during the wait: a `left_while_waiting` report;
- the limits on attempts, events and writes.

## Still needs a device

- The report from the failing launch, which says whether Android offered no camera at all, or
  offered cameras that M9Cam could not use, and whether the cameras came back during the wait.
