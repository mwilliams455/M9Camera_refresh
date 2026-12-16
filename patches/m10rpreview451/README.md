# M9Cam 4.51 — M10-R viewfinder stability

A stationary view can show a short brightness pulse with little change in
reported white balance or shutter time × ISO. A screen recording cannot
identify which camera callback or meter decision caused a particular pulse.
This test build addresses three ways a pulse can reach the screen.

- The provisional multi-field meter could drop its entire positive correction
  at 4% clipping. On a uniformly weighted 352-cell grid that boundary lies
  between 14 and 15 cells. Positive lift now tapers near the limit. Once
  clipped, the meter needs two distinct clean readings before it can restore
  lift. Highlight cuts remain immediate. A valid displayed exposure can still
  set the shutter pair under the existing release rules.
- During a rapid exchange of shutter time and ISO at almost constant product,
  M10-R Auto checks intervening 16 × 22 input grids for 550 ms after the
  latest such change. A small, spatially consistent residual after undoing
  camera gains and removing camera exposure can be damped by up to half a
  stop. A stronger pulse is eligible for 150 ms after a reciprocal
  change only if it follows the shutter direction, has at least 140 valid
  cells and roughly 90% of those agree. Actual exposure changes of 0.15 EV
  or more, large lighting changes and poor agreement pass through. These
  extra reads can cost GPU time. They never vote for exposure or white balance. Their
  gain affects the live texture only and is excluded from shutter selection.
- Recent and late display frames use the newest available matching inverse
  camera transform. For brief metadata loss the window can reuse the
  previously drawn Auto transform, including the actual inverse, for up to
  600 ms, subject to the original one-second colour age and identity checks.
  A held frame cannot renew the hold, become a meter vote or release a shot.

The 4.50 white estimator, RAW rendering, DNG profile, JPEG pipeline, lens
selection and other cameras are unchanged. No phone model is selected.

## Verification

The 18 new regression tests cover the clipping boundary, isolated and
sustained changes, reciprocal exposure pairs, a moving subject, pans, missing
or repeated textures and trace accounting. Native preview checks exercise
a later inverse, expiry, a reversed timestamp and AWB lock.

For a handset check, use M10-R with Auto exposure and Auto WB. Hold trees
against a bright sky, pan to a lamp above a dark path, then point at the path.
Compare a steady indoor view as well. If a pulse remains, export the log after
it. The M10RAWB449 draw451 summaries include switches to camera preview, GL
errors, held and late frames, WB steps, physical exposure and display scale
changes, clipping votes, meter source changes, and residual input correction.
