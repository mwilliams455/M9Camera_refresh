# 5.19: a measured lens's own colour error, taken out of M10-R mode (test switch)

**Correct the main camera's colours (test)**, `pref_m10r_phone_colour519`, off by default: M10-R settings, Advanced, Diagnostics and
comparisons. With it off every photo, RAW and viewfinder is what it was in 5.18. M9 and Monochrom are untouched.

## Why

M10-R mode works in two steps:

1. the phone's calibration says which colours its RAW stands for;
2. Leica's says what an M10-R would have recorded for those colours.

5.06 corrected the second step with charts photographed by a real M10-R. The first had never been checked. A phone whose calibration
makes reds orange hands orange to a perfectly good second step.

## The measurement

One printed card with twelve colours, two greys, black and white, in one spot in daylight: three photos from the test phone's main camera,
then two from a Leica SL3 ten minutes later. Both sides were read from the RAW, through each camera's own calibration, with the card's white made
neutral and the black print's veil taken off. The SL3's two photos agree to 0.24 (mean difference in a and b).

| Phone against the SL3 | Hue | Strength |
|---|---|---|
| Red, pink | 8 to 12 degrees more orange | |
| Orange | | 34 to 42 % stronger |
| Yellow | | 28 % stronger |
| Peach (nearest to skin) | 1 to 7 degrees more orange | 18 to 27 % stronger |

The ranges are for different assumptions about the daylight (its own reading, 5500 K, 6500 K); the finding is the same under each,
and the numbers used are those for 6500 K. One matrix that leaves white alone brings the mean difference over the twelve colours (CIEDE2000, lightness left out) from 3.3 to 3.9 down to 0.4. For a colour that was
left out of the fit it is 0.5, and 0.9 at worst. So the two sensors see colour alike, and the error is in the calibration.

## What it does

- Six numbers in the lens registry (`phoneColour519` in `peer_stream_profiles.json`), next to that lens's white translation: how much of the
  other two is added to each of X, Y and Z (D50). What stays of X, Y and Z themselves follows from the light's white, so that white
  and its greys do not move.
- The registry knows a lens by its sensor's calibration, never by brand or model. Any other lens keeps its maker's calibration, on this
  phone too.
- **Daylight only.** All of it at 4350 K and cooler, none at 3450 K and warmer, and evenly in between in mired. Nothing was measured under a lamp.
- The JPEG, the RAW's look, the preview inside a RAW and the viewfinder all have it. The exposure meter and the white balance do not, so
  neither changes with the switch. The pixels of the RAW are the sensor's, as before.
- Under a preset or a Kelvin value the light that is there counts (`PRESETLIGHT514`), not the dialled one.
- A photo keeps the setting of its shutter press. JSON: `phoneColour519` (`on`, `applied`, `measuredLens`, `lightKelvin`, `share`).

## Limits, and why it is a test

- **The SL3 is not an M10-R.** Part of what is taken out may be the SL3's own character. A real M10-R's charts say how far a Leica may
  lean from the true colour: reds 1 to 3 degrees towards pink, skin tones 3 to 5 degrees towards pink and 8 to 10 % weaker, orange-brown 5 %
  weaker. That explains little of the difference in reds and orange, but it could explain all of it in the hue of skin. There the correction and 5.06
  may take out the same thing twice.
- Against the SL3's own JPEG the finished card is no closer on average (3.4 without, 3.7 with). Reds and pinks match in hue
  (10 and 11 degrees off before, 0 and 2 after), but orange, yellow and peach come out 10 to 17 % weaker than the SL3's.
- One card, printed and not a published target, in one light, on one phone.

A chart with published values photographed by the phone would settle it without another camera.

## Checks

- `M10RPhoneColour519Test` (12): the card's own RAW values come out as the SL3 saw them (mean plain distance in a and b 8.3
  before and 0.9 after, none over 2.2); white, greys, meter and gains stay; other lenses and lamps; the fade; unusable numbers or
  calibration; the shipped registry; presets; the JSON; the switch.
- Golden renders: every earlier picture and viewfinder is bit-identical. Eight new pictures and the viewfinder have the switch on, and the photo, the viewfinder
  and the RAW are compared with each other.
- Real RAWs, off and on: two daylight photos keep blown highlights pure white, and a lamp-lit one does not change by a bit.

The card and test photos are private and are not in the repository.
