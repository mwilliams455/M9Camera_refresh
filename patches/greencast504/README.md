# M9Cam 5.04 · A small green cast out of M9's Auto white balance (test switch)

Based on 5.03. Version code 27517. One new switch, off by default (`M9GREENLEAN504`).

M9 settings, Advanced, Diagnostics and comparisons: **Take out a green cast (test)**, `pref_m9_green_lean504`.

## Why

A white window frame at night, warm to the eye, came out green in M9 mode (a* -7 to -9) and nearly right in M10-R
(a* -2). M9's own white estimators had stood aside there, so the photo used the phone's white.

The grey search behind the lamp white (4.19) reads the light from every photo's RAW. Its answer is only used when the
light is warm and the reading is warmer than the phone's; whether the phone's white leans green was never asked. On RAWs
from the test phone (Xiaomi 15 Ultra, main camera) with surfaces of known colour, in stops of green left in a grey
(red and blue together, against green):

| Surface | Phone's white | Grey search | With this switch |
|---|---|---|---|
| Paper under a lamp (2) | +0.03, +0.04 | 0.00, -0.01 | 0.00, -0.01 |
| Bedding under a lamp (3) | +0.04 to +0.05 | 0.00 | 0.00 |
| Lamp bulb reflections (2) | +0.07, +0.08 | +0.04, +0.05 | +0.04, +0.05 |
| Paper in low sun (3) | +0.04 to +0.05 | -0.01 to -0.02 | -0.01 to -0.02 |
| White door in low sun (3) | +0.07 | 0.00 to +0.02 | 0.00 to +0.02 |
| White box, window light | +0.06 | +0.04 | +0.04 |
| Radiator, lamp and window | +0.09 | +0.03 | +0.03 |
| Paper in cool daylight (4) | -0.01 to -0.03 | 0.00 to -0.01 | unchanged |

Over all 29 patches the average error goes from 0.049 to 0.021 stops. The low-sun photos show how well the two readings
do; outdoors in that light the correction itself does not run (below).

## What it does

Red and blue of the photo's white are both lowered by the same amount, so their balance, and with it how warm the photo
looks, stays the same. The amount is the lean between the phone's white and the grey search:

- never more than 0.10 stops (`CAP`): no known surface needed more than 0.09;
- fading from 0.20 and nothing from 0.32 stops. A frame full of leaves, grass or teal glass makes the grey search take the
  leaves for grey. Replacing half or more of three real photos with chart leaves, yellow-green or bluish green reads as
  0.33 to 0.56 stops, so those scenes keep their green;
- less when few of the brighter samples are near grey (none at 5 percent, full from 15);
- full up to EV100 8 and none from 10, exactly as the lamp white, so daylight outdoors is never touched;
- only for the phone's share of the white. The lamp white and the M9's estimator do not carry this lean;
- not with a flash, and never towards green: a white that leans pink is left alone.

The same rule sets the JPEG, the white saved in the RAW and the viewfinder (from its own reading, which includes how many
greys it saw). The switch is frozen at the press. Presets, Kelvin values and a measured white are not touched.

**With the switch off, no photo changes.** Each photo's JSON then says what would have been taken out:
`renderer.m9SceneWhite426.greenLean504.wouldRemoveStops`.

## The window at night

Phone's white 0.455 / 0.470, grey search 0.412 / 0.407: a lean of 0.175 stops, of which 0.10 is removed. Taking the
finished JPEG back through the M9 curve, the frame would go from a* -8 b* +11 to about a* -1 b* +5 (M10-R: a* -2 b* +8).

## Not settled

- That estimate comes from the JPEG. There is no RAW of that scene yet.
- Very dark photos: noise pulls the grey search towards too little green (0.1 stops and more at a median of 5 to 8 levels
  above black), so the true lean may be larger than read. The cap limits the correction either way.
- Pale or dull greenery could read between 0.05 and 0.3 stops and lose up to 0.10 stops of green in dim light. No real
  photo of greenery was available to test.
- Mixed lamp and window light has no single right white. There the greener of two patches goes from +0.14 to +0.12.

## Checks

14 new tests, with the known surfaces above as cases. 27 of 27 planted faults are noticed. The golden renders of M9
colour, Monochrom and M10-R are unchanged.
