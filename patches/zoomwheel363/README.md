# M9Cam 3.63 ZOOMWHEEL — a zoom wheel marked like a lens barrel

Parent: **3.62-zoomhold** (27362). Candidate: **3.63-zoomwheel** (27363). UI test build. Photos,
metering and the zoom pipeline are those of 3.61–3.62. No native library changes.

## Why

The user compared 3.62's straight zoom bar with the Leica camera app's press-and-hold zoom wheel.
A mockup of an M9-styled wheel with millimetre and frame-line labelling was approved.

## Change

1. **Zoom wheel** (`M9ZoomWheelView`, drawn on a canvas just above the lens pill):
   - **Opening:** pressing and holding a lens button opens it, and so does pinching.
   - **Turning:** sliding turns it under a fixed red index like an M lens barrel. The mark under
     the finger follows the finger, so dragging left brings longer focal lengths to the index.
     The ring can also be turned directly while it is open.
   - **Readout:** above the index, for example "50 mm" with "2.1× · 1x lens, 2.1× crop" beneath.
   - **Scale:** logarithmic (`M9ZoomWheelScale`), with fine ticks.
   - **Lens stops:** each real lens is labelled and marked with a dot.
   - **Ends of travel:** shaded.
2. **Labels** ("Zoom wheel labels", default **Millimetres**):
   - **Millimetres:** 35 mm equivalent focal lengths, from each lens's own metadata (the same
     figure as the HUD). The Leica M frame-line focal lengths 28, 35, 50, 75, 90 and 135 mm are
     printed as click stops, except where a real lens sits within about 12% (75 beside a 72 mm lens,
     90 beside a 99 mm lens). 200, 300 and 500 mm are printed without clicks. The lens buttons
     read in mm too (14 · 24 · 72 · 99).
   - **Zoom factor:** 0.6, 1, 2, 3, 4.1, 6, 10 and so on, with each lens's mm in small print and
     2× as a click stop.
3. **Clicks:**
   - Passing or landing on a stop gives a light haptic tick.
   - Releasing within 4.6% (0.045 in ln zoom) of a stop lands on it.
4. **Digital preset:** a 50 mm (or 2x) button joins the lens buttons, between 24 and 72 mm.
   - It zooms digitally, switching to the lens it needs. The zoom lock is set aside for that one
     move, as a lens tap would.
   - It is selected while the zoom sits on it.
   - It is shown only when "Digital zoom" is on and 50 mm is not within about 12% of a real lens.
5. **With zoom locked to a lens,** the wheel covers that lens's window only.
6. **"Zoom wheel" switch** (default on): off restores the straight bar of 3.62 and removes the
   preset button. The wheel also stands down to the bar when there is no lens metadata (video
   logical mode).
7. **Layout:** the wheel follows the lens cluster when the manual panel lifts it. The total-zoom
   indicator fades while the wheel shows its own readout.

## Tests

- `M9ZoomWheelScaleTest` (8, pure JVM):
  - focal length follows the lens in use times its crop;
  - the millimetre scale prints lenses and frame lines that do not crowd them;
  - the zoom-factor scale matches the lens buttons;
  - releasing near a stop lands on it, with clicks when passing or landing;
  - the mark under the finger follows it, clamped at both ends;
  - the 50 mm / 2× preset;
  - readout and detail text;
  - a locked lens shows only its window.
- Host JVM also passes `M9ZoomTest` 7, `M9ZoomHoldTest` 4, `ZoomControllerTest` 40,
  `ZoomSliderMapperTest` 6 and `M9Upstream2RZoomTest` 3 (68 in all).
- javac: the new errors in changed files are only libraries absent from host compiles
  (androidx ConstraintSet/ConstraintLayout, circularbarlib Motion, the generated R).
