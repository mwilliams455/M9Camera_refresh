# M9Cam 4.43 · Gallery loading and EXIF

Adapt [PhotonCamera 64b1bd6](https://github.com/eszdman/PhotonCamera/commit/64b1bd6696f300db1aa7ac6fdb5eaa59290a0778)
to the 4.42 gallery and its synchronised comparison viewer.

The camera passes the current thumbnail URI and available caption to the
viewer. Opening the gallery from an idle preview releases detached camera
resources on a worker. The existing semaphore serialises reopening. Other
pauses and active captures use inline release. Secure launches skip the
thumbnail handoff.

The initial folder scan runs in the background. A cached thumbnail covers
the transition to a loaded page. Adjacent previews and metadata are prefetched.
The EXIF panel shows a scrollable description where one exists and preserves
embedded line breaks. Histogram analysis waits for a swipe to settle and runs
off the UI thread.

M9Cam retains its thumbnail generation checks, shutter diagnostics, number
formatting and seek-based DNG reader. The reader bounds optional descriptions
at 64 KiB. Burst ZIP management is outside this gallery update. The capture
renderers, file writers and 4.42 comparison gestures are unchanged.

## Device checks

1. Tap a fresh camera thumbnail and immediately return. Repeat during a
   pending JPEG and DNG save. Check the camera reopens and both files remain.
2. Swipe quickly through JPEGs and portrait DNGs. Check the image, caption and
   histogram settle on the same photo. Expand a multiline description, then
   open a file without one.
3. Open Compare, zoom from either pane and rotate the device. Check the
   linked positions and EXIF panels. Check a locked launch separately.
