# M9Cam 5.15 · Colour speckle taken out of M9 and M10-R photos

Based on 5.14. Version code 27528. The finished JPEG of both colour modes. RAW files, the viewfinder, Monochrom and M10-R's
black-and-white JPEG setting are not touched.

## What was wrong

Photos taken indoors carry a grain of yellow, green and pink, several pixels across. At normal size it does not read as noise, but it
makes skin look rough and flat. Spread of colour (Lab a and b) in the flattest parts of skin and walls, at 12 MP size, from fine to
coarse grain:

| | fine | | | coarse |
|---|---|---|---|---|
| Photos of a full-frame camera, same room | 0.14 | 0.10 | 0.15 | 0.20 |
| M10-R, 50 MP, lamp light | 1.88 | 1.68 | 1.37 | 0.81 |
| M9, 50 MP, dim | 2.69 | 2.57 | 2.32 | 1.50 |

A phone's sensor gathers far less light than a full-frame one, so its colours differ from pixel to pixel, and the demosaic spreads
that out. The M10-R's own step (`m10rDetail4A.h`) looks at neighbouring pixels only. It was skipped in all nine 50 MP M10-R photos
looked at, and in three of eight at 12 MP. M9 mode works on the RAW and leaves the same grain. Neither firmware has a step for it, because
their sensors do not make it.

## What changed (`COLOURSPECKLE515`)

One step for both modes (`cpp/colourspeckle515/colourSpeckle515.h`), on the finished picture: in M9 mode after the last change and before the
JPEG is started, in M10-R mode before the detail step.

1. **How strong the speckle is comes from the picture itself**, per brightness. No camera, lens or ISO table, so it fits any phone.
2. A small copy (a quarter of the size from 24 MP, else half) is filtered along light and dark. Finer grain goes at full size.
3. **Where the colour differs by more than speckle would, it is real and stays.** That covers patches and edges, including edges between
   two colours of the same brightness.
4. Only colour moves. Each pixel's light and dark stays, and with it sharpness, hair, fabric and the look of the grain.

A clean picture is returned untouched. The result does not depend on the number of threads.

## Lit glass in a dark room

The first version measured speckle over every pixel of a brightness. In a photo of a patterned window in a dark room, everything bright
is coloured glass. The step took the glass for speckle (13 levels, against 5 at most elsewhere) and washed pieces of it towards grey. Now it
measures small tiles and lets the calmest quarter speak, limits each brightness to 1.5 times the speckle at the photo's most common
one, and has an absolute ceiling. The largest reading in 39 photos is 4.8.

## Result

| 12 MP size, fine to coarse | before | after |
|---|---|---|
| M10-R, 50 MP, lamp light | 1.88 1.68 1.37 0.81 | 0.68 0.35 0.24 0.20 |
| M9, 50 MP, dim | 2.69 2.57 2.32 1.50 | 1.04 0.62 0.51 0.44 |
| M10-R, 13 MP | 0.84 0.88 0.88 0.60 | 0.31 0.20 0.23 0.23 |
| M9, 13 MP | 0.88 1.00 1.25 0.95 | 0.39 0.34 0.46 0.49 |

**Limits.** A faint, fine colour pattern that fills most of a photo looks the same as speckle and is softened. Very faint patches of
colour in noisy light can lose a little of it.

**Time.** 0.8 to 0.9 s at 50 MP on four busy cores of a server. Not measured on a phone: `ms` in the photo's record says.

## Monochrom

Has no colour, so nothing for this step. What it has is light-dark grain, stronger than M9 mode's in the same scenes, and that is
partly its look. It needs a decision of its own.

## Switch and record

**Clean colour speckle** (`pref_colour_speckle515`) under the diagnostics of both colour modes, on unless switched off, one setting for every
lens, frozen with the photo. On because it repairs a fault of the phone's picture; the switch is for comparing. The photo's JSON has
`colourSpeckle515`: `CLEANED`, `ALREADY_CLEAN`, `OFF`, `UNAVAILABLE` or `FAILED`, with the speckle measured. If the step cannot run,
the photo is saved as it was.

## Checks

- `host/`: made-up pictures with known speckle, on x86, under the address, undefined-behaviour and thread checkers, and as ARM64 code. Since 5.44 it also has strong colours, whose speckle that version measures by colour ([keptexposure544](../keptexposure544/README.md)); older sources of the step fail those checks.
  All four make the same pictures to the last bit.
- `ColourSpeckle515Test`: the switch, both menus, the place in each renderer, and a photo that survives a missing library.
- The golden renders: every earlier picture is unchanged with the step off (M10-R) or before it (M9). New pins hold the result.
