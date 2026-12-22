# M9Cam 4.82 · M10-R white fix: a daylight number, and the middle answer

Based on 4.81. Version code 27495. Only the comparison JPEG `_B_WhiteFix` changes. The photo, its DNG and
the live view are the same as 4.81 and 4.80, with the switch off or on. The switch, its place in the menu,
the file name and the cases without a second JPEG are 4.81's (`patches/m10rwhitefix481/README.md`); a switch
turned on in 4.81 stays on.

## Why

4.81 was measured on daylight photos after it was built. Two faults showed:

- **Daylight whites stay green.** 4.81 kept the old red number, 1.4547, for daylight. White paper by a window
  at sunrise, four shots, asks for 1.51 to 1.53.
- **Low sun turned yellow.** Paper and a white door in direct winter sun, three shots: the Leica selector is
  split between about 4,300 K and 5,500 K there. 4.81's numbers tip most of the 25 answers to 5,500 K, and
  their mean lands near 5,000 K, which fits neither. The paper went from b\* +5 to +16.

## What changed

1. **Daylight red is 1.55** (`whiteFix481.daylightRed` in `peer_stream_profiles.json`). Lamp red stays 1.30,
   blue stays 1.1855, and the phone's own DNG interpolation still fades between the two calibrations.
2. **The fix uses the middle of the 25 answers, not their mean.** Temperature, red and blue each take their
   own median. When the answers split into two groups, the larger group wins.

### How firm 1.55 is

It is a judgement within a measured range, not a measured value:

- Read as plain white, the paper gives 1.47 to 1.57, depending on the exact tint of the window light.
- Printer paper usually contains brighteners that glow blue in daylight. Modelled for typical paper and
  window glass, the true number would be 1.50 to 1.65.
- A grey wall in the same photos, which should not glow, gives mostly 1.48 to 1.50 if its paint is neutral.
- The low sun does not narrow it further: at about 3,900 K the lamp and daylight calibrations share the work.

A white surface without brighteners next to the paper, in daylight without direct sun, would settle it.

## Measured on RAW files from the phone

This stage's code, run on a computer through the same renderer. a\* above 0 is magenta, below 0 green; b\*
above 0 is yellow, below 0 blue.

| White object | Photo | 4.81 `B_WhiteFix` | 4.82 `B_WhiteFix` |
|---|---|---|---|
| Paper, window at sunrise | -6.4 / -9.2 | -6.0 / -9.3 | -3.3 / -9.3 |
| Paper, low sun | +2.0 / +4.7 | +1.8 / +16.4 | +1.6 / +6.0 |
| White door, low sun | +1.1 / +6.4 | +0.9 / +16.2 | +0.9 / +7.5 |
| Paper, 2,700 K LED | +4.2 / +6.3 | +1.3 / +4.2 | +1.8 / +4.5 |
| Duvet, same bulb | +2.8 to +3.1 / +2.7 to +3.7 | +1.3 to +1.4 / +2.5 to +3.6 | +1.2 to +1.3 / +2.7 to +3.8 |

The paper at sunrise stays blue in every version: the light was about 12,000 K and the selector's coolest
answer is about 7,500 K.

Steadiness, eight near-identical versions of each photo (shifted by up to 24 pixels or exposed 4 %
differently), largest colour change of a white between two versions, with the 4.82 numbers:

| Photo | Mean of 25 | Middle of 25 |
|---|---|---|
| Low sun, three shots | 5.4, 3.0, 2.1 | 4.5, 1.9, 1.4 |
| Duvet by lamp and window | 1.1 | 1.6 |
| Duvet by lamp | 3.0 | 2.9 |

## Sidecar

`whiteFix481` as in 4.81, with revision `M10R_WHITEFIX482` and `middleTargetRedBlue` in place of
`meanTargetRedBlue`.

## Not verified

- Not tried on the phone, and the time for the 25 answers there is still unknown (`durationMs`).
- The daylight number, as above.
- Low sun comes out 1 to 2 b\* yellower than the photo.
- No real M10-R photo of the same scenes exists to compare with.

## Tests

`M10RWhiteFix481Test`, 13 tests. The test of the mean is replaced by one of the middle answer: a 13 to 12
split gives the larger group exactly, an even number gives the half-way point, and no answers is an error.
`M10RWhiteFixMenu481Test`, 2 tests, is unchanged.
