# M9Cam 5.14 · White balance presets in the light that is there (M10-R)

Based on 5.13. Version code 27527. M10-R photos, their RAW files and the viewfinder with a preset or a colour temperature chosen by
hand. M10-R on Auto or with a measured white, M9 and Monochrom are not touched.

## What was wrong

On Tungsten under a household LED lamp, yellows and skin came out too strong and too warm. In a test photo a pale orange plastic toy
was (228, 169, 2): no blue left, and with it no fine colour.

The renderer first turns the phone's RAW into what an M10-R's sensor would have recorded, then applies the white balance gains and the
colour matrices that go with them. The phone's calibration for that first step depends on the light. 5.10 took it for the *chosen*
white: with Tungsten (3230 K in the camera's own terms) under a lamp Auto reads as 2630 K, the RAW was converted as if the light were
3230 K. A real sensor records the same thing wherever the white balance dial stands. Under that lamp a grey card reached the M10-R's
processing with 5.8 % too much red and 4.6 % too little blue, before any gain. A copy of the calculation in a separate program gives
the colours of the real photo to within a few levels, and with the light's own conversion the toy becomes (221, 169, 59).

It affected every preset and temperature that is not the light's own, in proportion to the distance.

## What changed (`PRESETLIGHT514`)

- The phone's RAW is converted for **the light that is there**. Only the gains, and the matrices after them, belong to the chosen white.
- The light is **the phone's own automatic white**, which keeps measuring under a preset. It is taken in the lens's own calibration and
  held inside the range M10-R's Auto keeps it in (2500 to 7504 K).
- The photo, its RAW and the viewfinder still come from one function, so they agree.
- The white written into the RAW is the one the chosen gains make neutral under that conversion.
- Without a usable phone white the chosen white stands in for the light, as in 5.13.

**Why the phone's white and not M10-R's own Auto reading.** In 27 RAW files from the test phone (lamps, oven light, window light, sun,
overcast) a grey converted with one or the other differs by 0.2 % in red and 0.3 % in blue in the median, 2.9 % and 1.6 % at most. The
phone's white is there for every lens and every frame, it moves smoothly, and it costs nothing.

**The viewfinder** redraws its table when the light moves by more than 1 %, measured from what is on screen. A camera record that does
not confirm automatic white balance (`LIVEWHITE513`) does not replace a light that a better record gave, unless none came for five
seconds.

## What to expect

Presets change by as much as the light differs from them. Under a warm lamp, Tungsten is a little less warm, and yellows, oranges, skin
and greens are less strong. In four lamp-lit RAW files, white paper, a duvet and a radiator now have on Tungsten the warmth they had at
3000 K in 5.13. Very strong oranges can still end with little blue: that limit is the M10-R's own processing.

## In the photo's JSON

`m10rPhotoWhiteBalance.leicaWhite510.light514`: `status` (`APPLIED`, `NO_PHONE_WHITE`, `UNUSABLE_LIGHT`), `phoneWhite`, `limited`,
`lightNeutral`, `lightKelvin`. `kelvin` and `phoneNeutral` beside it now describe the white the chosen gains stand for under that light.

## Checks

- `M10RPresetLight514Test`: the conversion is the light's own for every white; the gains and what follows stay as in 5.13; a grey is
  recorded as on Auto; the RAW's white; a preset in its own light is what it was; a missing, broken or extreme phone white; the JSON;
  and for the viewfinder the held light, slow drift, and records that do not confirm Auto.
- `M10RWhiteRoutes510` (golden render): photo, RAW and viewfinder share the light; the table is kept for a small movement or an odd
  record and drawn again for another light.
- **Golden pictures:** the three `white510` cases change on purpose, because the phone's white is not the chosen one in any of them.
  Every other M10-R picture, and all of M9 and Monochrom, are the same to the last pixel.
