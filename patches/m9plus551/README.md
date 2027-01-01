# M9PLUS551: the M9+, a fourth camera (5.51)

The M9+ has the M9's colours and keeps more of what is very bright and very dark. It stands next to the M9 in the camera tray. **The M9 itself does not change**: its 72 reference pictures, shared with Monochrom, are the same to the pixel, and an M9+ photo with Range set to Off is an M9 photo.

The idea of offering these two things on top of the M9's look comes from [M9 Pro Max](https://github.com/LiJianle/leica-m9), a modified M9 firmware by LiJianle. Everything here is written for this app; neither its code nor anything from a Leica firmware file is in it.

## Range: Off, Standard, Strong

A tab of its own in the tray.

- **Dark areas are lifted** by half a stop (Standard) or one stop (Strong). What counts is how dark the surroundings are, not the single pixel, so texture and edges keep their contrast. Full lift from 5.5 stops below white downwards, none from 2.2 stops below white upwards; black stays black.
- **Bright areas roll off**: the upper half of the brightness range is compressed so that twice white becomes white.
- **The sensor gets less light when the scene needs it.** If the M9's meter says that more than 0.1 % of the picture would be white, the photo is exposed up to one stop darker (all of it from 0.5 %) and brought back afterwards. First the sensitivity goes down, then the time, and never from above a hundredth of a second to below it, because of lamps that flicker. Not with a sensitivity or a time set by hand, and not in a series of exposures.
- **Noise limits the lift.** The phone states its noise with every photo; where the shadows would become too grainy, the lift shrinks, to a third at most.

The viewfinder shows the lift, though from the pixel alone and by the sensitivity instead of the noise, so it can differ a little from the photo. It does not show the roll-off.

## White balance fine-tuning

Nine steps warmer or cooler and nine pinker or greener, on top of whatever white is set, Auto included. The white is worked out exactly as on the M9; the steps only move the colour that counts as grey. One step is 2.1 % of red against blue, or 1.4 % of green. At 0 and 0 nothing is done.

**Fine-tune** is at the bottom of the white balance list, and a row in the M9+'s image settings leads to it too. The panel takes the place of the controls, so that the whole viewfinder stays in sight and shows every step: a dot on a colour grid (warmer to the right, greener to the top), a button for each single step, Reset and Done. On a narrow screen the grid gets smaller, not the words or buttons. For a screen reader the buttons and numbers do all that the grid does.

Viewfinder, photo and the DNG's white get the same. When the lens changes, the next lens takes over the white without the steps, so they are never added twice. A "±" stands beside the white balance while it is fine-tuned, and holding that control goes back to plain Auto.

## The DNG

The sensor data stays as it came. Around it the file says:

- the fine-tuned white as its as-shot white,
- the brightness that the darker exposure left out, as its baseline exposure,
- the M9's look, as before,
- the range, as a `ProfileGainTableMap` (DNG 1.6): for 64 points along the long side and 256 brightnesses, how much to change a pixel,
- the photo's own share of the corner brightening. Photos take only a part of the phone's map (about a quarter on a lens that darkens much), but the file carried all of it, so its corners opened brighter than the JPEG's. In M9+ files the map is now written with the photo's share, and its colours are kept. The other cameras' files are as before.

An editor cuts its picture off where the sensor ends, before it applies the range. What the sensor lost is therefore white in the file, while the JPEG has a pale tint there from the colours that were not lost.

Rendered by a small reader written from the DNG definition, three photos open 1.1 to 2.3 levels (of 255) from their JPEGs on average, in the corners and in the lifted shadows as well. No RAW editor was available to try; an editor that does not know the tag shows the file without the range.

## The camera itself

- Its own saturation, contrast, sharpness, lens falloff, range and fine-tuning. White balance, exposure compensation and the test switches are the M9's, like any control on the camera body.
- Files end in `_M9plus`.
- The cards in the tray keep the size they had with three cameras, and the row scrolls. On a wide screen they fill the width.
- The first-start page and the list of cameras show it without further changes, because they follow the list in `CameraPorts`.

## Measured

Three photos from a phone, rendered with the photo code of the app. Share of pure white, and mean brightness (of 255):

| Scene | Off | Standard | Strong |
|---|---|---|---|
| Person at a window | 4.5 %, 86 | 3.2 %, 95 | 3.2 %, 105 |
| Sunrise over land | 6.9 %, 105 | 0.2 %, 112 | |
| Dim room with a window | 2.3 %, 90 | 0.4 %, 93 | |

These photos were exposed like the M9's, so much of what is no longer white is a pale tint and not detail. Detail needs the darker exposure, which has not been photographed yet. The price is grain: in the dark parts of the window photo it grows from 4.3 to 5.1 (Standard) and 7.0 (Strong). In the dim room the noise limit cut the lift to 0.22 stops.

The range step takes about 0.1 s for 12 megapixels on a PC with four threads.

## Checks

- All 2,746 tests of the app pass in one process, among them the new `M9Plus551Test`, `M9Headroom551Test`, `M9WhiteShift551Test`, `M9Range551Test`, `M9PlusDng551Test` and `FineTune551Test`. 145 faults planted one at a time are each caught by a test.
- The 72 reference pictures of the M9 and Monochrom and the 80 of the M10-R are unchanged.
- `host/`: the range step against a plain version in double precision, with 1, 3 and 8 threads, on random pictures with black, noise, blown areas and odd sizes: at most 0.56 of 65,535 apart, which is the rounding. PC and ARM64 agree to the bit. GitHub repeats this with the address checker.
- New reference pictures: nine of the M9+, among them one with Off that has to equal the M9's, one of 50 megapixels, one held upright and two with fine-tuning.
- Rewritten tests: `CameraPortsTest` (the order of the cameras now has the M9+ in it), `M9CameraPickerTest` (the stand-in for the screen knows the range), `RendererSwitchLifecycleTest` (the M9+ uses the M9's viewfinder) and `M9GreenLean504Test` (it compares the text of a line that now also hands over the fine-tuning). `RendererSwitchLifecycleTest` and `SettingsHelp532Test` also have new tests, for the way to the panel and back.

## Limits

- Not tried on a phone.
- How much room to leave is judged from the meter's picture of 32 by 24 fields. A very small bright spot can be missed.
- The photos on the M9+'s card and on the Range tab are the public-domain coffee cup that is already on the first-start page (`patches/onboarding532/README.md`), developed with Standard and Strong.
