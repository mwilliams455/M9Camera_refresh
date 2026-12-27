# M9Cam 5.17 · No more green whites in M10-R mode on phones the app is not calibrated for

Based on 5.16. Version code 27530. M10-R photos, their RAW files and the viewfinder, and only on a lens the app has no registered calibration
for. The registered lens (the Xiaomi 15 Ultra's main camera) renders exactly as before, and so do M9 and Monochrom.

## Why

The M10-R's own Auto white looks for whites near the M10-R's line of lights. A phone's colour matrices, as its maker wrote them, can put
real whites well beside that line. The app corrects that with a registered translation (WHITEFIX481), and there is one for one lens. Any other lens had only
what it learned from ten minutes of daylight (AUTOCAL465); lamps never taught it anything. Until it had learned, the selector went through
uncorrected matrices.

It showed in two RAWs from another make of camera developed in M10-R mode: a white duvet came out clearly green. With the test phone's own lens made
unrecognisable, 25 of its photos did the same, and the camera's own whites (Daylight, Tungsten and so on) were green in every one.

## What it does (`M10RLens517`)

1. **The translation comes from the frame.** Every phone names its own white with each frame. The row scale that puts this white on the nearest point of the
   M10-R's line is the lens's translation for the light of that frame. It corrects green to magenta. How warm or cool the picture is stays
   the Leica selector's decision.
2. **What a lens learned in daylight still counts** for the daylight calibration, where a green scene can fool the phone's white. The lamp
   calibration always takes the frame's.
3. **The answer stays near the phone's own white:** at most 5 mired warmer or 15 cooler. Matrices can be wrong from warm to cool as well, and the
   phone's white does not show that part. The calibrated lens's own answers lie mostly 0 to 35 mired to the cooler side of the phone's.
4. **The camera's own whites and Kelvin** (WHITE510, PRESETLIGHT514) use the same translation.
5. Without a phone white, or with matrices that would need a scale outside 0.5 to 2.5, the selector is not asked and the phone's white is used.

Nothing here knows a brand or a model. It needs the two standard matrices every RAW phone reports. It does not need the pixel mode or binning fields: many
phones do not report them, and a first version that asked for them would have done nothing there.

## Result

The test phone's lens made unrecognisable, against the same photos with its calibration. Tint is the distance from it, green to magenta.

| 25 photos on Auto | 5.16 | 5.17 |
|---|---|---|
| tint, mean | 4.2 | 1.9 |
| tint, worst | 20.1 | 6.0 |

| 11 lamp-lit photos, green to magenta (Lab a) | 5.16 | 5.17 |
|---|---|---|
| Tungsten, mean, worst | 11.6, 12.1 | 1.6, 4.4 |
| Daylight, mean, worst | 13.0, 13.8 | 1.8, 5.0 |

| White duvet, another make of camera (Lab a) | 5.16 | 5.17 | that camera's own JPEG |
|---|---|---|---|
| first RAW | -8.9 | +0.9 | +0.4 |
| second RAW | -6.1 | +0.5 | +1.2 |

Three made-up sensors, with matrices 20 to 30 percent off in red or blue: seven photos each stay within 3.0 of green to magenta. Up to 13.7 before.

**Limits.** The phone's own white is trusted for the tint. Where it is fooled, as by a wall of leaves, the picture follows it until the lens has learned
from daylight. A lens stays up to about 7 (Lab b) off from warm to cool. A registered calibration is still better than either. No phone other than the test phone has been tried.

## Record

The photo's JSON: `peerCalibrationTrial.profileId` is `this_frame_517`, with the translation in `lensEntry517`. `m10rPhotoWhiteBalance.nearPhone517` has the
phone's white, the selector's answer, how much of the step was allowed and the white used. `NO_LENS_TRANSLATION_517` says that there was none.

## Checks

- `M10RLens517Test`: the scale, both lights, the limits, the viewfinder, and that a registered lens never comes here.
- The golden renders: all 46 earlier M10-R pictures are of a registered lens now, as on the test phone, and are unchanged. Six new ones are of an
  unknown lens that reports neither pixel mode nor binning, three of them with matrices a third off in red and a fifth in blue. Their greys must agree
  with those through right matrices.
