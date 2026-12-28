# LENSCOLOUR525: any lens, the same colours (5.25)

A phone's calibration says what its RAW values stand for, and it is not quite right. Everything after that step is the same for every phone, so this is where
lenses may differ and where they have to be made alike. Up to 5.24 the app corrected one lens of one single phone, in M9 mode by default, in M10-R mode as a
test, and not at all in Monochrom. 5.25 changes that in three ways.

| | Up to 5.24 | From 5.25 |
|---|---|---|
| Which modes | M9 (on), M10-R (test, off) | All three, one switch, on |
| Which phones | The one that was measured | Every phone of that model |
| Lenses nobody measured | Nothing | An estimate from the phone's own JPEG colours: a test switch, off, daylight only |

The numbers themselves are 5.19's (`patches/lenscolour519/README.md`): six, measured with one colour card on the phone's main camera and a full-frame reference
camera in the same daylight. No picture, profile or brand is involved, and no other lens has been measured yet.

## 1. One correction for all modes

`lens/LensColour525` holds the two switches and the estimate. The step stays where it was in each mode: between the phone's calibration and the look, in
daylight only, faded out from 4350 K to 3450 K, whites and greys untouched.

- **M9**: the same pictures as 5.24, bit for bit.
- **M10-R**: `pref_m10r_phone_colour519` is gone. What was its test is now on. Whoever had left it off gets less orange reds, pinks and skin, and calmer
  oranges and yellows in daylight. Lamp light is unchanged.
- **Monochrom**: new. A grey is a weighted sum of a colour's X, Y and Z, so a wrong colour becomes a wrong grey. The weights also depend on the light, and that is
  now read through the measured lens as in M9 mode. JPEG, DNG and viewfinder share it.

What it does to Monochrom's greys, for the twelve colours of the card in daylight, against the greys that the reference camera's colours give through the same
weights (mean difference in L*):

| Filter | Before | After |
|---|---|---|
| None | 1.8 to 1.9 | 1.0 to 1.2 |
| Orange | 2.4 to 2.5 | 1.3 |
| Red | 2.8 to 2.9 | 1.4 to 1.6 |

The switch keeps M9 mode's name from 5.23, `pref_m9_phone_colour521_v523`. Whoever switched it off there now has it off in all modes.

## 2. Every phone of a measured model (LENSMODEL525)

The registry knows a lens by a fingerprint of what Android reports about it: sensor size, levels, optics and six colour matrices. Two of the six, the
calibration transforms, describe the single phone, so a second phone of the same model had another fingerprint and got nothing.

There is now a second fingerprint without those two. The measured numbers can be shared because each phone's own part is taken out of its RAW in a separate
step: the red and blue scales multiply channels, which that part does as well, and the six numbers act after it.

It is used only where the phone's own part is what Android describes: present for both lights, no mixing of channels, red and blue within a factor of 1.2 of
green. Of 54 public RAW files from other phones that carry one, 49 stay within 5 %, two reach 10 and 17 %, and three lie far outside (a factor of 1.7 to 2.9).
Phones like those three are not recognised by their model. Phones that share their matrices differ by up to 5 %.

The exact phone always comes first, and two entries for one model settle nothing. A model is told apart by its geometry, optics and matrices together, never by
its name: some makers ship the same matrices in many models.

The photo's record says `THIS_SENSOR`, `SAME_MODEL` or `NO` under `recognised525`.

**Not checked on a second phone.** The test builds one: another calibration transform, and a RAW that differs by exactly that. All three modes then give the
same colours to 0.1 %. How well a maker's calibration transform describes a real second phone is unknown here.

## 3. An estimate for lenses nobody measured

Android reports with every photo the conversion that the phone uses for its own JPEGs (`COLOR_CORRECTION_TRANSFORM`), also when the app asks for none. On
the measured lens, in daylight, it is nearer to the reference camera than the RAW calibration is:

| Mean colour error over the card (CIEDE2000) | Daylight | 2700 K lamp |
|---|---|---|
| RAW calibration, as without a correction | 3.3 | 4.9 |
| The phone's JPEG conversion | 2.1 | 5.7 |
| Measured numbers | 0.4 | not used |

It is not better everywhere: orange, red, peach, pink, brown and yellow gain, while indigo, purple, blue and green lose a little. This is one lens. That is why it
is a test, off by default.

The difference between the two conversions is expressed as the same six numbers, so nothing after it had to change. It is used only if

- the lens is not in the registry,
- the phone's automatic white balance was measuring,
- the conversion is neither an identity nor just what the app had asked for,
- its rows add up to 1 within 10 %, no colour is added to another by more than 0.35, and none shrinks below 0.6 or grows above 1.5. Daylight stays within
  0.15 and 0.82 to 1.07 on the measured lens; its lamp matrices reach 0.44 and are refused,
- the light is daylight as the phone reads it: nothing at 4200 K, all of it from 5000 K. In the app's reading of the photos on hand, the phone puts lamps at up to 4050 K and daylight at 5400 K or more.

The photo's record says under `estimate525` whether it was used, or why not.

## Where to find it

Settings of each mode, Advanced, Diagnostics and comparisons: **Correct the main camera's colours**, and below it **Estimate the colours of other lenses (test)**.

## Checks

- `LensColour525Test` (13, new): the estimate against the measured card, daylight only, what is refused, all three modes alike, the settings at the press.
- `LensModel525Test` (6, new): another phone of the model is known, anything else is not, and both phones give the same colours in all three modes.
- `M10RPhoneColour519Test` (one new): the estimate in the M10-R photo, viewfinder and record.
- Golden render: all 52 earlier M9 and Monochrom pictures are unchanged, 8 are new. Of 65 M10-R pictures one changes on purpose
  (`skin520-new-installation`, which leaves every switch alone), 4 are new.
- 2,052 unit tests. 34 planted faults, one at a time: each is caught by these tests.
- No native code changed.
