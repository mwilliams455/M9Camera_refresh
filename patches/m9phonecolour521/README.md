# M9PHONECOLOUR521: the lens's own colour error, and lamps read as lamps, in M9 mode (5.21, test switch)

**Correct the main camera's colours (test)**, `pref_m9_phone_colour521`, off by default: M9 settings, Advanced, Diagnostics and
comparisons. With it off every photo and the viewfinder are what they were in 5.20. M10-R and Monochrom are untouched.

It does two things on a camera whose lens has been measured (the test phone's main camera). Any other camera stays as it is.

## 1. In daylight: the lens's colours

`M10RPHONECOLOUR519` found that the phone's calibration makes reds orange and warm colours too strong, and corrects it in M10-R mode
(`patches/lenscolour519`). M9 mode reads the RAW through the same calibration, so the same error enters. The M9 steps that follow (sensor model,
its correction, golden browns, oranges, yellows) were fitted to charts from real M9s as if the phone saw colour perfectly. Nothing in them allows for
the error, so taking it out does not count anything twice. The numbers are the same six.

The same colour card as in 5.19, in daylight, finished M9 photo against the Leica SL3's JPEG:

| | Off | On |
|---|---|---|
| Hue error, mean of twelve colours | 9.8 degrees | 7.6 |
| Hue error, warm colours | 12.7 | 7.7 |
| Hue error, peach and brown | 12.8 | 7.0 |
| Strength of yellow (chroma) | 47.2 | 46.0 |
| Greys | | within 0.1 of before |

**It is still the M9 look.** The SL3 is only the measuring tool; the aim is the M9. So the published ColorChecker colours were also sent through
M9 mode as this phone's RAW, at the brightness of a normal exposure, and compared with M9 mode on a phone without the error. That is what the M9 steps were fitted for.
Beside it, what the notes have of a real M9's daylight chart (LeicaRumors 2012, `docs/notes/M9_SENSOR_KAF18500_NOTES.md`):

| Lab hue and chroma | Off | On | M9 mode, faultless phone | Real M9 |
|---|---|---|---|---|
| Orange | 61, 66.5 | 59, 57.8 | 59, 58.0 | 78, 59 |
| Orange yellow | 78, 68.8 | 78, 66.7 | 78, 66.9 | 94, 69 |
| Yellow | 95, 75.7 | 96, 70.7 | 96, 70.6 | 101, 75 |
| Light skin | 45, 27.1 | 39, 22.0 | 39, 22.3 | 36, 12 |
| Dark skin | 51, 27.9 | 49, 24.0 | 48, 23.4 | 65 (other M9 charts 41 and 54) |
| Foliage | 134, 31.5 | 131, 30.2 | 131, 30.1 | chroma 34.6 |
| Mean difference from the faultless phone, 18 colours (CIEDE2000) | 2.5 | 0.2 | | |

Overall strength stays (median 1.05 and 1.04 of the chart's own colours). The warm colours lose what the phone had added (1.04 to 0.96).

**Against a real M9's RAW and JPEG (added 27 December 2026).** The table's last column is one web photo with unknown settings, and its pale light skin turned out
to be wrong. Imaging Resource's still life (`M9hSLI0160`, firmware 1.176, ISO 160, studio light) has a 24-patch ColorChecker at the front, as RAW and
JPEG straight from the camera. Its photos are copyrighted and are not in this repository. Same chart, brightness matched to within a few L*, greys made neutral:

| Lab hue and chroma | Off | On | Real M9 |
|---|---|---|---|
| Light skin | 48, 25.0 | 40, 20.7 | 41, 22.1 |
| Dark skin | 52, 33.0 | 49, 27.8 | 54, 27.3 |
| Orange | 68, 71.2 | 65, 59.7 | 70, 73.6 |
| Orange yellow | 82, 76.8 | 82, 68.7 | 86, 76.7 |
| Yellow | 97, 84.3 | 98, 71.3 | 95, 82.4 |
| Yellow green | 123, 62.7 | 122, 54.2 | 112, 68.4 |
| Mean difference from the real M9, 18 colours (CIEDE2000) | 4.2 | 4.0 | |

Both skin colours land on the real M9 with the switch on. Oranges and yellows are then 10 to 20 % too weak. A phone without the error shows the same, so
that part belongs to the app's model of the M9's sensor (4.16), not to this phone. It is not changed here.

**Yellows.** `M9YELLOWFIX468` raises yellows only above a certain strength, because real M9s make those richer. The error had made
yellows stronger than they are, so without it the card's yellow fell short of that point and lost 17 % of its strength. The point moves
down by ten codes with the correction (from 35-50 to 25-40).

## 2. Under lamps: the light that is there

A household lamp marked 2700 K is 3530 to 3670 K to the phone's calibration. The M9 steps that depend on the light took it for something half way
to daylight. Read through the lens's measured translation (`M9PRESETLIGHT518`, already used by the presets) the same lamps are:

| | Phone's calibration | Through the lens |
|---|---|---|
| White patch of a card under a 2700 K lamp | | 2870 K |
| The phone's Auto white, same photo | 3533 K | 2977 K |
| The phone's Auto white, a room with such lamps | 3669 K | 3069 K |

What is left above 2700 K is small. The phone's own Auto white is not aimed exactly at the lamp, and the translation has some error of its own. It makes no
difference to the picture whether an M9 step hears 2700 or 3000 K: all of them are at or near their lamp end by then.

With the switch on the M9 steps use that light. The card under the lamp, finished M9 photo against the SL3's JPEG: hue error 12.5 to 8.9 degrees,
yellow 56 % too weak to 34 %, peach and brown about the same (9.7 and 10.6). The white patch comes out a little warmer (b\* 6.2 to 8.0).

**The six colour numbers do nothing under lamps.** They were measured in daylight, and in M10-R mode numbers for lamps made faces harsh
(`patches/skindefault520`).

## In between

From 3450 K (lamp) to 4350 K (daylight), measured through the lens, one fades into the other evenly in mired, as in M10-R mode. At the daylight end the M9 steps keep
the light as the phone reads it, because that is what they have been judged with there. All of the phone's saved test photos but one lay outside
that range: lamps 2840 to 3360 K, daylight from 4390 K.

Presets and Kelvin values keep their own white, in the photo and in the RAW's tag. The steps follow the light the phone saw. If it saw none, the preset is taken at
its word. A light too far from white to have a temperature changes nothing.

White balance, exposure and RAW files do not change. A photo keeps the setting of its press. JSON: `m9PhoneColour521` (`on`, `measuredLens`, `phoneKelvin`,
`lightKelvin`, `lampReading`, `colourShare`, `yellowReach`).

## Also here: a lens change could undo an M9 switch

Changing the lens loads that lens's stored settings, except those on a list. **Take out a green cast (test)** (`pref_m9_green_lean504`) was missing from it,
so a change of lens could put it back to an older state. It is on the list now, and so is the new switch.

## Limits, and why it is a test

- The SL3 is not an M9. Some of the difference is its own character.
- One printed card without published values, on one phone.
- Skin comes out calmer in daylight: on one face the cheeks' chroma goes from 51 to 43, and a yellow patch on a lit nose from 62 to 45. Whether
  that is closer to life is for a person who knows the face to say.
- Blue and cyan, already weaker than the SL3's, lose another 4 to 5 %.

## Checks

- `M9PhoneColour521Test` (14): daylight, lamps, the fade between them, greys and highlights, other lenses, unreadable and coloured light, presets with and without a
  light, the yellow step, one starting point in photo and viewfinder, the settings screens, a press, a change of lens.
- Golden render: all 42 M9 and Monochrom pins of 5.20 are unchanged. Six `m9/colour521-` cases pin the switch on.
- The native yellow step gives the same pixels with and without its colour table for reaches of 0, 4.1, 8.2 and 10. The viewfinder's shader matches the
  photo's step within 0.0003 codes for every colour.
- The host checks `colour_parity477`, `exact489` and `exact497` also use the yellow step with its new starting point.
- Six real photos (four in daylight or near it, two under lamps) are byte for byte those of 5.20 with the switch off.

The photos are private and are not in the repository.
