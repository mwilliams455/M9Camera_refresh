# M9Cam 4.81 · M10-R white balance fix, saved as a second JPEG

> **Replaced by 4.82** (`patches/m10rwhitedaylight482/README.md`). In low sun this version's second JPEG turns
> yellow, and its daylight number leaves daylight whites green. Its results under lamps stand.

Based on 4.80. Version code 27494. A switch, off by default, saves a second JPEG of each M10-R Auto
photo from the same RAW with only the white balance changed. The photo itself, its DNG and the live
view are the same as 4.80 with the switch off or on.

This replaces 4.80's test (A, B, C). Measured on the first 4.80 photo, B and C made the whole room
yellow and slightly green, so both rules are gone, with their switch, file names and records.

## Why

Whites come out magenta in M10-R Auto under household lamps. The cause is the phone-to-M10-R
translation: its red number, 1.4547, was fitted from three captures in October and used for every
light. Measured on RAW files from the test phone:

- white paper under a 2,700 K LED bulb, two shots: the bulb's printed temperature needs a red
  number of 1.27 to 1.34, not 1.45;
- a white duvet under the same bulb reads the same colour as the paper;
- an oven's filament lamp also reads too red with 1.45.

In daylight the same cut would turn whites green. So the number has to depend on the light.

## What the second JPEG changes

1. **Two red numbers instead of one.** The phone has two factory calibrations, one for lamp light
   (illuminant A) and one for daylight (D65). Red is **1.30** on the lamp calibration and **1.4547**
   on the daylight one; blue stays 1.1855 on both. The phone's own DNG interpolation fades between
   them, so there is no new curve: the effective red is about 1.30 at 2,900 K, 1.375 at 4,000 K and
   1.43 at 5,500 K.
2. **A steadier answer.** The Leica selector sorts the scene into classes, and in mixed light a tiny
   change of framing can flip its answer. The fix asks it 25 times, with the translation nudged by
   up to 3 % in red and 2 % in blue, and uses the geometric mean of the answers. The selector's own
   arithmetic is unchanged.

Both are app logic, not recovered Leica firmware behaviour.

**The daylight number is provisional.** It is today's value and waits for photos of white paper in
daylight. It moves photos under lamps by 3 mired or less over 1.35 to 1.60, so lamp results do not
depend on it. If the paper asks for another value, only `daylightRed` changes, in a new version.

First reading, 22 December: printer paper by a window at sunrise, four shots, asks for 1.51 to 1.53, so
1.4547 is probably too low and leaves daylight whites slightly green. Brighteners in printer paper push the
true value higher and green window glass pushes it lower, so it stays open until a white without
brighteners is photographed outdoors next to the paper.

## Use

In M10-R mode: Settings, Advanced, Diagnostics and comparisons, **M10-R white balance fix
(comparison)**, directly under Save diagnostic files. Then M10-R, Auto white balance, JPEG or
RAW + JPEG, single shots, main camera.

| File | White |
|---|---|
| `IMG_….jpg` | As before. The DNG keeps this white. |
| `IMG_…_B_WhiteFix.jpg` | The fix. |

## Measured on RAW files from the phone

The code in this stage, run on a computer through the same renderer. a\* above 0 is magenta, b\*
above 0 is yellow.

| White object | Photo | `B_WhiteFix` |
|---|---|---|
| Paper, 2,700 K LED | +4.2 / +6.3 | +1.3 / +4.2 |
| Duvet, same bulb | +2.8 to +3.1 / +2.7 to +3.7 | +1.3 to +1.4 / +2.5 to +3.6 |
| Radiator, lamp-lit room by day | +2.4 / -0.4 | -1.0 / -0.6 |

Some warmth is meant to stay: the Leica selector averages what it measures with a preset, so it
does not neutralise lamp light completely.

Steadiness, 12 RAW files with 8 near-identical versions of each (shifted by up to 96 pixels or
exposed 4 % differently), largest colour change of a white between two versions. Measured with the
research prototype, whose answers this code reproduces:

| | Worst | Average |
|---|---|---|
| 4.80 | 6.1 | 1.9 |
| Two red numbers only | 11.9 | 2.6 |
| Two red numbers and 25 answers | 4.3 | 1.6 |

The two red numbers alone are less steady than 4.80 in mixed light, so the two parts belong together.

## When no second JPEG is saved

- The fix gives the same white as the photo (within 1 mired and 0.0005 uv): `SAME_AS_PHOTO`. Expect
  this in some daylight photos.
- The lens has no numbers: `NO_NUMBERS_FOR_THIS_LENS`. They are part of the lens's own entry in
  `peer_stream_profiles.json` (`whiteFix481`), found by the sensor's fingerprint, never by brand.
  Only the main camera has them. Other lenses keep 4.65's learned translation.
- Fewer than 13 of the 25 answers come from the selector: `TOO_FEW_PICKS`.
- Manual or locked white balance, DNG-only output, the replay benchmark, other renderers.

If the second JPEG fails to save, the photo and its DNG are kept and a message says so.

## Cost

A second full render after the photo is published, plus the 25 answers: 0.06 to 0.43 s on a
computer, **not timed on the phone** (`durationMs` in the sidecar will show it). With the switch on,
the overlapped JPEG hand-off for 50 MP shots is off for these photos.

## Sidecar

`rendererDiagnostics.m10rPhotoWhiteBalance.whiteFix481`: revision `M10R_WHITEFIX481`, status, both
translations, the 25 answers (`pickKelvinRedBlue`; null where the selector declined), their mean,
temperature, tint and neutral of the photo (`a…`) and the fix (`b…`), `durationMs`, and the saved
file name (`file`) or a `failure`. 4.80 recorded its extra files as `.dng`; the name here is the
JPEG that was saved. Tint is positive on the magenta side.

## Not verified

- Not tried on the phone.
- The daylight number, as above.
- No real M10-R photo of the same scene exists to compare with.
- The 4.3 worst case is the lamp-lit duvet photo; one selector class still flips there.
- Skin and strong reds are not touched beyond what the white balance does.

## Tests

`M10RWhiteFix481Test`, 13 tests: both reds come from the lens entry and the shipped entry is usable,
the nudges, the mean, one flipped answer, only the daylight calibration taking the daylight number
(by light, not by slot), equal numbers giving the ordinary translation, the white carrying both
through every step, ordinary selector runs untouched, solving the averaged white back to the phone
from wrong starting temperatures, lamp red lowered and daylight red not, the recorded file name,
the shutter switch, the hand-off from the photo's own render, and the extra render always clearing.

`M10RWhiteFixMenu481Test`, 2 tests: the switch is on the M10-R screen after Save diagnostic files and
not on the M9 screen. Packaging checks the packaged screen too.

Also run once on the computer, not part of CI: on nine M10-R RAW files the 25 answers match the
research prototype within 3 parts in 10 million, and three full photos are pixel-identical to 4.80
with the switch off and on.
