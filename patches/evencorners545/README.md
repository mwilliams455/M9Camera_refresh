# EVENCORNERS545: a photo's corners as bright as its middle (5.45)

Every lens gives its corners less light than its middle. With each photo the phone sends a map of how much brighter every part has to be made. This version adds a switch, **Even out dark corners**, off by default, in all three modes. It knows nothing of the maker or model of a phone.

## Why corners are dark

Two things were found in photos taken with four lenses of one phone.

1. **The phone holds back in dim light.** What is made brighter is noisier too. In 67 RAW photos from all four lenses, the main camera's map was the same map in different strengths: all of it in good light, four tenths of it in a lamp-lit room, less than two tenths in near darkness. Its corners were then left up to 1.6 stops short. The telephotos and the ultra-wide were short by .1 to .3 stop at most.
2. **M9 mode holds back in any light.** It takes only as much of a map as makes the outer half .3 stop brighter (`SHADINGLUMANORM1A`). The notes give no reason. On the main camera and the ultra-wide the corners of a finished M9 photo are 1.3 to 1.5 stops darker than the phone's map would make them, and on the telephotos not at all. Monochrom and M10-R mode take the whole map.

A real M9 has dark corners as well with a wide lens: .9 stop with a 35 mm lens at f/2.8. **Lens falloff** in M9 mode does that on purpose, on top of even corners.

## What the switch does

- **What a lens needs is learned from its photos in good light.** The strongest map of each lens is kept, for up to six lights, since lamps need a slightly stronger one than daylight. Every photo counts, also with the switch off and during the lens setup. The registry has the full maps of the one measured lens, from 18 photos.
- **A weaker copy gets the rest.** A map is a weaker copy when what it adds is a fixed share of what the full one adds, within .05 stop. The 1,411 pairs of maps of one lens were all within .022 stop. Lenses are kept apart by what the camera reports of them, and so are apertures. Any other map is left as it is. Nothing is ever made darker.
- **M9 mode takes all of the map** while the switch is on, in any light.
- **Only the brightness changes**, in all colours alike. The white balance of a photo and the matching of lenses go on reading the phone's own map, so neither depends on the switch.
- **The RAW file carries the same map**, so it opens with the same corners.
- The viewfinder is as before.
- The switch as it was at the press counts.

Learning needs a photo, because the viewfinder's maps on the measured phone never settle. A lens that was only used in dim light has nothing to go by, and its photos stay as they are.

## What it costs

Four photos rendered in M9 mode with the switch off and on:

| | corners brighter by | middle brighter by | grain in the corners | turned white |
|---|---|---|---|---|
| main camera, lamps, ISO 1250 | 2.1 stops | .1 | 1.7 times | 0 % |
| ultra-wide, lamps, ISO 2000 | 2.2 | .1 | 1.7 times | 2.3 % more, the window |
| main camera, room in daylight | 2.6 | .1 | 2.4 times | 0 % |
| main camera, outdoors | 2.3 | .2 | 2.3 times | 5.3 % more, all of it sky |

Brightness is that of the finished picture, whose curve is steeper than the light: 1.4 stops of light are 2.1 to 2.6 there. Grain is the step between neighbouring pixels in the finished picture. White balance is the same in every pair.

So a bright sky in the corners can lose its colour in M9 mode. That and the noise are why the switch is off by default and says both.

The photo's record tells what was done (`evenColour538.evenCorners545`: `state`, the strength of the phone's map and of the full one, and by how much each place was made brighter).

## Checks

- 2,596 tests in one process, no failures. New: `LensCorners545Test` (28) and `M10RCorners545Test` (1, for a zoomed RAW). Two tests of the lens setup (`LensMatchFeedback526Test`, `LensTries543Test`) now wait up to a minute for a comparison instead of 4 and 12 seconds, because one ran out of time on a busy machine. What they check is the same.
- 80 planted faults, one at a time, are all caught.
- Every reference picture from before is unchanged (70 of M9 and Monochrom, 78 of M10-R). Four new ones have a dim photo with the switch on. In three of them the colour patches differ from those of the same scene in bright light by at most .17 of 255, and with the switch off by 24 to 38. The fourth is on M10-R mode's Auto in warm light, and its white is the same as with the switch off.
- The rule that a photo's white is read with the phone's own map was broken on purpose in M10-R mode, and the check of the new pictures caught it.

Measured on one phone only. A phone that never sends a fuller map in good light than in dim light gains nothing from the switch, except in M9 mode, which then takes all of its map.
