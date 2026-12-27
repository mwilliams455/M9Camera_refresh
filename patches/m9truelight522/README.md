# M9TRUELIGHT522: the light that is there, in daylight too (5.22, the test switch of 5.21)

Part of **Correct the main camera's colours (test)**, `pref_m9_phone_colour521`, off by default, for a camera whose lens has been measured. With the
switch off every photo and the viewfinder are what they were in 5.21. So are photos under lamps with it on. M10-R and Monochrom are untouched.

## What was wrong

The phone's calibration misreads the colour of the light. 5.21 dealt with that under lamps, where 2700 K reads as 3600 K. In daylight it kept the phone's
reading, "because that is what the M9 steps have been judged with there". That reading is wrong too: it calls daylight strongly green.

| Photo | Phone's reading | Through the lens |
|---|---|---|
| Colour card in the sun | 6270 K, Duv +0.032 | 5070 K, Duv -0.003 |
| A sunny scene | 5940 K, Duv +0.031 | 4810 K, Duv -0.003 |
| A room by day | 5580 K, Duv +0.023 | 4430 K, Duv -0.009 |
| Overcast, outdoors | 8570 K, Duv +0.037 | 7740 K, Duv +0.001 |

White balance hides this, because grey comes out grey either way. But the model of the M9's sensor (`M9DATASHEET416`) is built for the light it is told, so
the green reached every other colour: oranges, yellows and yellow-greens lost strength, and greens turned towards blue.

The M9 steps now get the light read through the lens's measured translation in every light, not only under lamps. That is the whole change. The colour
numbers of 5.19 and the start of the yellow step fade between lamp and daylight as before.

## Against a real M9

Imaging Resource's still life (`M9hSLI0160`, firmware 1.176, ISO 160, studio light) has a 24-patch ColorChecker at the front, as RAW and JPEG straight from the
camera. The photos are copyrighted: they were measured, and are not in this repository.

First a check of the method. With grey made neutral, that RAW through the app's firmware steps alone (matrix, curve, encoding) gives the camera's own JPEG within
0.56 CIEDE2000 on average over the 18 colours. So the firmware part is right, and differences come from what goes into it.

Then the chart's published colours as this phone's RAW, in the card's daylight, as finished photos. Lab hue and chroma, greys made neutral, brightness
matched:

| | Off | On, 5.21 | On, 5.22 | Real M9 |
|---|---|---|---|---|
| Light skin | 48, 25.0 | 40, 20.7 | 44, 20.9 | 41, 22.1 |
| Dark skin | 52, 33.0 | 49, 27.8 | 54, 27.7 | 54, 27.3 |
| Orange | 68, 71.2 | 65, 59.7 | 69, 70.4 | 70, 73.6 |
| Orange yellow | 82, 76.8 | 82, 68.7 | 83, 76.1 | 86, 76.7 |
| Yellow | 97, 84.3 | 98, 71.3 | 97, 82.7 | 95, 82.4 |
| Yellow green | 123, 62.7 | 122, 54.2 | 115, 62.6 | 112, 68.4 |
| Foliage | 132, 37.6 | 129, 34.6 | 123, 35.2 | 123, 38.0 |
| Red | 38, 79.6 | 30, 69.6 | 31, 67.5 | 33, 66.6 |
| Cyan | 221, 33.1 | 219, 32.2 | 222, 32.4 | 244, 35.2 |
| Mean difference, 18 colours (CIEDE2000) | 4.2 | 4.0 | 2.8 | |
| The same without brightness | 3.6 | 3.4 | 1.9 | |
| Strength of the warm colours | 1.02 | 0.90 | 1.00 | 1 |

Real faces in daylight turn up to 5 degrees warmer than in 5.21 and keep their strength; they stay calmer than with the switch off. Brightness does
not change.

## What was tried instead

- **A new sensor correction fitted to that chart.** Fitted to the RAW values it turned light skin 14 degrees towards orange, fitted to finished colours 3 to 7
  degrees, and it made greens a fifth too strong. One chart in one light is also little to fit six numbers to. Not used; nothing here is fitted to that photo.
- **Dropping golden browns, oranges and the yellow lift.** A real M9's RAW does not need them: they turn its brown 8 and its orange 5 degrees too yellow. But
  the sensor model does not see colour exactly as that sensor does. Without them this phone's dark skin comes out 13 degrees and its orange 10 degrees too red,
  and its yellows a fifth too weak.

## Limits

- Cyan stays 22, bluish green 10 and sky blue 6 degrees too green. Cyan and sky blue were so before. The other blues and purples are within 2.
- One real M9, one chart, one studio light. The chart's age and glare are not known.
- On the user's printed card against a Leica SL3 the mean hue error is about the same as in 5.21 (7.9 and 7.6 degrees; 9.8 with the switch off). Orange and yellow
  come closer to the SL3, peach goes 4 degrees away from it. The SL3 is not an M9.
- Another lens or phone stays as it is until its lens is measured.

JSON: `m9PhoneColour521` has `trueLight` and `lightRevision` in place of `lampReading`.

## Checks

- `M9PhoneColour521Test` (16, two of them new): the M9 steps against the same steps worked out in the test for the light that is there, in five lights from sun to
  lamp; five chart colours against numbers worked out apart from the app; everything 5.21 checked.
- Golden render: 44 of the 48 M9 and Monochrom pins are those of 5.21, among them both with the switch on under a lamp. The four with daylight in their light changed.
- No native code changed.
