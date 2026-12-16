# 4.50 — M10-R Auto white balance in the viewfinder

4.49 evaluated every grid independently. A single inconclusive solve could
switch to another source of white, and the 750 ms limit for admitting an
input grid also retired a display transform that still had time left.

The M10-R colour worker now tracks the displayed red/green and blue/green
ratios in log space. A large shift needs two agreeing measurements with
distinct sensor timestamps. A repeated grid cannot extend a hold or confirm
a change. A brief failure holds the previous white. After 1.25 s of missing
evidence the display moves towards the current camera white in small steps.
Contradictory solutions also time out. A new session, physical camera, control
identity or a long gap starts fresh. Presets, manual white and AWB lock bypass
the filter. There is no phone make, model or lens list in the filter.

The sensor grid must still pass the original timestamp, exposure, identity,
calibration and gain checks. A display transform has its own 1 s freshness
limit. An unchanged white can reuse the colour cube. Exact texture matches
can update the inverse ISP gains, boost and matrix at the frame rate. The
existing exposure, shutter and RAW white decisions are independent of this
display state. JPEG and DNG continue to use the same per-photo source white.
A viewfinder hold during a lighting change may therefore differ from a new capture.

## Verification

- M10RPreviewWb450Test covers isolated spikes, intermittent and persistent
  failures, confirmation timing, duplicated and stale observations, source
  changes, invalid metadata and sustained lighting changes in both directions.
- The M10-R native render checks now follow a valid preview with an entirely
  clipped grid, a doubled ISO and different phone gains. The same colour cube
  must survive with the new inverse, and a locked or switched camera must
  reject that transform. The reference photograph hashes are unchanged.
- A development replay used 16 archived RAW measurement grids, 48 synthetic
  8-bit previews per grid at 250 ms intervals, inverse phone neutrals for
  gains, identity CCM, sRGB encoding and independent noise of -1, 0 or +1
  code per channel (Java Random seed 450). Comparing direct selector/phone
  switching to the temporal filter, 103 of 752 adjacent within-scene steps
  exceeded 1/8 stop in either source ratio before filtering and zero after.
  This isolates the selector and fallback. It does not measure real display
  pixels, the handset ISP or a physical camera.

## Field check

At 1× in M10-R Auto, hold the camera steady under indoor lighting for 20–30 s
with a moving subject. Then move from the lamp to a window and back, and try
a different lens, a preset and Auto again. Check for whole-frame yellow/cool
flashes and for a single smooth adjustment to each real change. M10RAWB449
DRAWN entries now show the input evidence, displayed red450 and blue450
ratios. The live view diagnostics include wbEvidence450, wbRed450 and
wbBlue450. The existing photo route449 remains independent.
