# M9Cam 4.70 · M9 backlit subject fix

Based on 4.69. The package is unchanged and the version code is 27483. As before, nothing changes unless **Backlit subject (test)** is on. The switch keeps the same setting, so if it was on in 4.69 it stays on. It acts only in M9 colour mode with Auto exposure.

## Why

On 20 December, 4.69 was tested on flowers in front of a window. The rule measured the scene correctly: a 4.9-stop gap between the bright window and the darker part, and a wanted lift of +3.5 stops. But it never switched on. 4.69 required 8% of the frame to be near white at the phone's own exposure, and here only 2.2% was. The phone had exposed for the window, so the window was not white yet. Compensation of +2 had to be set by hand.

The same photo showed a second problem. At the exposure used, the live meter read the darker part only 0.26 stops brighter than the photo. 4.69 assumes 0.65 stops. Had 4.69 switched on, it would have overshot: the darker 60% would have landed around 62 instead of 47.

## What changed

**Switching on.** It still needs a 3-stop gap between the bright tenth of the frame and the darker 60%. It still needs a wanted lift of at least 0.25 stops. Now it also accepts either of two signs of a backlit scene:

- At least 8% of the frame is near white at the phone's exposure, as in 4.69.
- **New:** the frame's middle sits 3 or more stops below its brightest tenth. That means the phone exposed for the bright background and left most of the frame dark.

It stays on while the gap is 2.5 stops or more and either 5% is near white or the middle is 2.5 or more stops below the brightest tenth.

**Meter over-read.** The fixed 0.65 stops is replaced by 0.28 stops plus 1.6 stops times the near-white fraction at the phone's exposure, kept between 0.2 and 0.95. For example:

- the flowers (2.2% near white) get 0.31;
- the lamp shot (26%) gets 0.70.

On 47 stored photos this formula predicted the real over-read with 0.23 stops of scatter. The fixed value scattered 0.26 and, on average, ran 0.31 high.

Everything else is as in 4.69: the target, the subject guard, the 4.5-stop cap, compensation adding on top, and the timing.

## Check

All figures are the offline model on stored sidecars. None of them come from a phone running 4.70.

**The flowers:** +3.15 stops over the phone's reading, against the +2.46 you set by hand. Scaling your photo by the difference, the darker 60% lands at about 50 and about 14% of the frame goes white, mostly the window. That is within target B's 5–15%. At ISO 2500, the M9's maximum, that needs about 1/18 s, so a handheld shot may blur.

**52 stored photos with meter data:**

| Photo | 4.69 | 4.70 |
|---|---|---|
| 19 Dec 11:45, lamp behind | +1.00 | +1.05 |
| 12 Dec 10:12:19, outdoor sky | +1.17 | +1.18 |
| 12 Dec 10:12:34, outdoor sky | +0.77 | +0.79 |
| 12 Dec 10:12:28, outdoor sky | +0.53 | +0.67 |
| Bus with a bright window (12:42) | off | +2.41 |
| The other 47 | off | off |

The closest scenes that stay off are a living room with the window behind (middle 2.8 stops below the bright part) and a room lit by a TV (2.5). Ordinary rooms with a lamp or dark corners measured 2.5 or less.

## Limits

- The new switch-on test is set from one new backlit photo and the stored set. The 3-stop line is a judgement; the living room at 2.8 misses it narrowly.
- The over-read formula still leaves about ±0.23 stops of error per scene.
- Shutter speeds get long in dim backlit rooms once ISO reaches 2500.
- With the switch off, photos are unchanged.

## Sidecar

`backlight469` now reports revision `M9BACKLIGHT470`. Its `estimate` adds three fields:

- `medianToBrightGapEv`: how far the middle of the frame sits below its brightest tenth;
- `meterOverReadEv`: the over-read used for this scene;
- `qualifiesBy`: `near_white_area`, `median_below_bright` or `none`.

The constants block replaces `assumedMeterOverReadEv` with `meterOverReadModelEv` and adds `engageMedianGapEv`.
