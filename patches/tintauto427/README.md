# M9 automatic phone tint (4.27)

The phone tint correction from 4.22 is now always on, and its **Phone tint correction (test)** switch is gone from the settings screens. A kind of light (warm or daylight) is corrected from its **third** reading instead of its twelfth.

## What it does

As in 4.22: in the M9 live view with auto white balance, the app learns how far this phone's colour calibration leans green or magenta, from the phone's own auto white readings. Warm light (4500 K and below) and daylight are learned separately, for each lens. Presets and Kelvin values are moved by the learned lean before they go through the phone's calibration, so a real light of that colour renders neutral.

- **Auto white** is not moved by it. The 4.26 scene white already gives the learned tint to the M9 estimator.
- **Nothing learned yet:** no change. A phone whose calibration is accurate learns about zero.
- **Still learning:** each kind of light keeps its latest 48 readings and uses their median, so it keeps refining after the third.
- **The old switch key** (`pref_m9_phone_tint`) is no longer read. Photos taken with a preset or Kelvin value always carry the samples learned up to the shutter.

## Why three readings

From the test phone's auto photos with sidecars (5–12 December), the phone's own reading of each photo's light:

| Kind of light | Readings | Median lean (Duv) | Spread (SD) |
|---|---|---|---|
| Warm | 15 | +0.0204 | 0.0017 |
| Daylight | 7 | +0.0251 | 0.0037 |

How far the median of n random readings lands from the median of all of them, 9 times in 10:

| n | Warm | Daylight |
|---|---|---|
| 1 | 0.0031 | 0.0064 |
| 3 | 0.0015 | 0.0044 |
| 6 | 0.0014 | 0.0028 |
| 12 | 0.0012 | 0.0013 |
| nothing learned | 0.0204 (the whole lean) | 0.0251 |

Three readings remove about 93% of the warm lean and over 80% of the daylight lean. Twelve add little for lamps, and the daylight figure keeps improving as more readings arrive anyway. Fewer than three would let one fooled reading through: the median of three ignores one.

Three readings take roughly half a minute to a minute of moving the camera around in one kind of light, against two to four minutes for twelve.

## Limits

- These are per-photo readings across several days, so they likely scatter more than live readings within a minute. The sample is small, from one phone.
- Readings are sorted by colour temperature, not by what the light is. Window light just under 4500 K counts as warm until lamp readings replace it, as happened on the test phone (warm lean 0.026 early, 0.022 later).
- It corrects tint only, not a colour temperature error in the phone's calibration.

## Tests

`M9PhoneTint422Test` (10 tests, 2 new):

- the shutter snapshot always freezes the samples, whatever the old switch held; auto white is never moved; a damaged or empty store changes nothing;
- two readings are not used, the median of three ignores one fooled reading, and the two kinds of light count separately;
- neither settings screen has the phone tint switch.

The 4.15, 4.19, 4.21, 4.24, 4.25 and 4.26 white balance suites, and the settings and renderer lifecycle suites, still pass unchanged.
