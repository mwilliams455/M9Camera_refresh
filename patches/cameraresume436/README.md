# M9Cam 4.36 · Camera resume

Based on 4.35 Monochrom centre-weighted metering. This ports the resume change
from [PhotonCamera a9c439c](https://github.com/eszdman/PhotonCamera/commit/a9c439cf834e424a10af3b204c138bb9528310eb).

A second camera activity can replace the shared capture controller while the
first activity is paused. Closing the second activity can leave the shared
reference empty. The returning fragment now publishes its own controller
before starting preview workers. The shared reference is also volatile so
camera and save workers see the change. The existing ownership check on
destruction stays in place.

## Verification

Two Robolectric cases in GalleryPauseLifecycleTest simulate a cleared reference
and a reference still pointing to another controller. Each checks the controller
at worker startup and again after resume. The original five cases still run.

For a device check, open the camera, lock the phone and launch M9Cam from the
lock screen if available. Close that session, unlock and return to the original
camera. Check that preview restarts, then focus and shoot at a non-default zoom.
Repeat after a gallery visit and confirm a Monochrom bracket completes and that
the next shot can be taken.
