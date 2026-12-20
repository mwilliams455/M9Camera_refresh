# M9Cam 4.71 · Plain M9 meter (test) and a cleaner lifted live view

Based on 4.70. The package is unchanged and the version code is 27484. There are two changes, both in M9 colour mode only:

1. A new off-by-default switch, **Plain M9 meter (test)**. With it on, Auto exposure is set the way a real M9 meters.
2. The live view no longer washes out when the exposure is lifted a long way, and at every lift it is brought down to the photo's brightness. This change has no switch, and it affects the live view only, not photos.

## 1. Plain M9 meter (test)

### What it does

A real M9 in Auto meters a centre-weighted average of the whole frame and sets the exposure that brings that average to a fixed level. With the switch on, the app does the same:

- The meter averages the frame's linear brightness. The weight falls off from the centre as a Gaussian with a radius (sigma) of a quarter of the frame's short side.
- It picks the exposure that brings that average to **0.122**.
- This replaces the app's own scene placement: the low-key target, the highlight and lift caps, the separate tone placement and the face trim.
- Exposure compensation adds on top of Auto. As with Backlit subject, it no longer holds Auto in place.
- If **Backlit subject (test)** is also on and engages, it takes precedence. When it releases, the plain meter takes over again.
- A tap to meter still meters the tapped spot, as before.
- The first reading applies at once. After that, the exposure only changes when two readings in a row agree on a change of more than 0.15 EV, so the live view does not pump.

### Where 0.122 comes from

The level comes from 30 real M9 JPEGs, the LensTip samples. Each JPEG was turned back into linear light through the M9 contrast curve of its own setting. At no compensation, the centre-weighted average was 0.122. The scatter was 0.16 EV over all 30 and 0.09 EV over the 15 taken at 0.

**Limit:** those cameras ran pre-release firmware, so the level could differ slightly on a release M9.

### How the live meter is read

The live meter reads the phone's processed preview. That preview reads brighter than the photo renders the same exposure. The meter allows for this with the same scene-dependent correction as the backlight rule: 0.28 EV plus 1.6 EV times the near-white fraction.

To check it, the plain meter was rebuilt from the live meter data stored with 48 earlier photos. It was then compared with the answer measured on those photos themselves:

- Median difference: −0.02 EV.
- Half of them fell within −0.09 to +0.11 EV.
- Scatter: 0.20 EV.
- The worst two were +0.58 EV (the 08:53 flowers) and +0.71 EV (one indoor scene).

This check used the stored 4×6 field summaries, not the finer grid the phone meters on.

### What to expect

All figures below are offline, on stored photos.

- **42 of 51 stored photos** are within ±0.5 EV of what the app already does.
- **The app is darker than a plain M9 by more than 0.5 EV on 7:**
  - the car (1.7 EV);
  - the cat (2.1);
  - the flowers (1.4);
  - the 12:41 plant (1.1);
  - the table (0.9);
  - two rooms (0.6–0.7).
- **The app is about 0.5 EV brighter than a plain M9 on 2.**
- **Backlit scenes:** a plain M9 meter gives the same or a darker exposure than the backlight rule. On the 20 Dec 10:19 flowers it would have given +3.67 EV over the phone's reading, 0.42 EV less than 4.70 used. With both switches on, the backlight rule still decides those scenes.

## 2. Lifted live view

### Why

The live view runs the sensor at the phone's own exposure, because that is the meter's reference. A lift is shown by multiplying the preview up to 16× on the GPU. On the 4.70 flowers test, the live view at 16× was washed out, with a pink veil over the blacks. The recording, aligned against the photo, showed two causes:

- **A black floor.** Near black the phone's preview is not neutral. In the darkest 5% of the frame, red sat about 4 codes above green and blue about 0.6 codes above (R 5.7, G 2.0, B 2.6 in 8 bits). This is likely a black residual multiplied by the phone's white balance gains. Multiplied 16×, the photo's black (6, 5, 4) showed as (49, 14, 25) in the live view.
- **The preview's own shadow lift.** Through the mid-tones the live view was 0.33–0.46 EV brighter than the photo, so highlights also went white early.

The stored sidecars show the same red-heavy darkest cells at every high lift: +2.2, +2.5 and +4 EV. At +1.7 EV they were close to neutral.

The brightness gap is not limited to large lifts. The display maths was run on the raw preview panel stored with each of 45 M9 colour photos, with the stored preview curve, matrices, lens falloff and gain, and compared with the photo. At the median the live view read 0.35 EV brighter than the photo, at every lift. 4.14 measured 0.25–0.40 EV the same way round.

### What changed

- **Black floor.** The black floor is measured from the raw preview about four times a second and smoothed over about a second:
  - The measurement takes the darkest 5% of the frame, counting only cells that are actually dark. At least 3% of the frame must be dark for any measurement to be made.
  - Each channel's excess over the lowest channel is removed fully. Half of the shared part is removed too, so the darkest shadows keep some depth.
  - Each channel's removal is capped at 0.003 linear.
- **Display brightness.** At every lift, the display gain drops by the same over-read the meter allows for: 0.28 EV plus 1.6 EV times the near-white fraction, between 0.2 and 0.95 EV. On the flowers that was 0.34 EV.
- **Black floor fade-in.** The black floor only shows once it is multiplied up, so its removal fades in with the lift. Nothing is removed up to +1 EV, half at +2 EV and all of it from +3 EV.
- **Simulated result.** On the 45 stored photos, the median gap between live view and photo went from +0.35 EV to about +0.05 EV through the mid-tones (spread 0.18 EV). On the four photos lifted 2× or more it went from about +0.5 EV to under +0.1 EV. On the 16× flowers, the darkest areas went from (32, 17, 18) to (5, 4, 5) in 8 bits; the photo has (6, 5, 4). The middle tones went from 121 to 93; the photo has 95.
- **What is untouched.** Only the drawn live view changes. The meter, the other live probes, the exposure decisions and the photo are all unchanged.

### Limits

- This could not be tested on the phone here. The black floor is read from the same 32×24 raw panel the sidecar stores, and the shader change was not run on a GPU.
- The fix makes the blacks neutral and pulls the mid-tones down by about the measured amount. The deep shadows still come from an 8-bit preview multiplied up to 16×, so they will look coarse and noisy. Only a longer preview exposure would fix that.
- A genuinely coloured dark area that fills the darkest part of the frame, such as dark red cloth with nothing blacker in view, would be pulled towards neutral in the live view. The per-channel cap limits how far.
- The simulation leaves out the live view's saturation step, and was checked against stored photos, not on the phone.
- The over-read is an average. A few scenes will look darker in the live view than in the photo: in the simulation the worst was 0.39 EV darker, on a backlit scene with a large bright area.

## Sidecar

The exposure plan's `renderedAutoPlacement2D` gains two blocks.

**`plainMeter471`**, recorded whether the switch is on or off:
- `enabled`, `active` and `state`;
- `appliedEv`;
- the `estimate`: the centre-weighted level at each bracket step, the target level, the over-read used, the step used and the planned EV.

**`liveDisplay471`**:
- the display gain;
- the over-read trim, applied at every lift;
- the black floor weight;
- the black floor, as measured and as applied;
- the number of dark cells in the last panel.

`userEvAddsToAuto469` is now true when either test switch is on.

## Checks

- **Unit tests:**
  - `M9PlainMeter471Test` (9): the inverse curve, grey scenes placed at the M9 level, extrapolation and limits, the centre weight measured from a synthetic meter image, the timing rules, the menus and the switch scope. With both switches on, the backlight rule wins.
  - `M9LiveDisplay471Test` (7): the black floor fade-in, the over-read trim at every lift, the per-channel floor and its cap, decoding of the preview curve, smoothing and expiry. The floor is removed on the display draw only.
- All synthetic data; no photos are committed.
