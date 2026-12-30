# SAMELIGHT537: a matched telephoto learns from the picture which light it is in, and matches are worked out better (5.37)

With 5.36 the brightness of a matched telephoto was right, but white things were still about 5 units (CIELAB) too blue in it, and an ultra-wide showed wood and yellow too orange. Two faults of the app and one weakness of the lens setup were behind that.

## What was measured

One kitchen by day, RAW photos in M9 Auto with four lenses, twice on one day. The same surfaces were found in the photos of all lenses, and the white that each lens would have needed was worked out from them.

| Error of the telephoto's white (red / blue, %) | As in 5.36 | With the match for daylight | With the one for lamps |
|---|---|---|---|
| 69 mm, 12:54 | +4.4 / −5.4 | +2.6 / −2.8 | +5.7 / −8.7 |
| 95 mm, 12:54 | +1.2 / −6.6 | +2.1 / −2.6 | +2.5 / −10.1 |
| 69 mm, 10:02 | +4.5 / −7.0 | +2.8 / −3.8 | +5.4 / −9.3 |
| 95 mm, 10:02 | +4.1 / −5.2 | +5.1 / −0.5 | +4.9 / −7.8 |

The ultra-wide's white was right within 2%. The light in the front of the room is warmer than at the window, which plays a part, but the comparison uses the same surfaces in the same place, so it does not explain the difference.

## What was wrong

- **The kind of light was judged by its warmth alone.** A match has one half for daylight and one for lamps. Daylight in a room with wooden furniture can be as warm as a lamp (here 3,900 K), and then the app mixed both halves. For the white that
  was wrong: the light still behaved like daylight.
- **The main camera's own correction was applied at another strength.** It depends on the light, and a matched lens used the phone's first reading instead of the finished white. In the kitchen it was 0.60 instead of 0.87.
- **A setup in front of mostly one colour gave the others too little weight.** The ultra-wide's daylight half came from about a hundred colours, nearly all of them green, and one orange-red that was treated as a stray.

## What it does now

- **SAMEVIEW537:** when the lens is changed from the reference to a matched telephoto, the app lays the telephoto's viewfinder picture over the middle of the reference's. Where both show the same thing, each half of the match says what the telephoto
  should have recorded there, and the half that agrees is used for the white and for the reading of the light. It takes about half a second after the new lens has settled, and the change is gradual. It works in M9 and M10-R mode, for Auto and for
  presets, in the photo, its RAW file and the viewfinder.
- There is no answer when the two views do not show the same thing, when neither half fits, when the match has only one light, after the ultra-wide, and in Monochrom mode. Then the warmth decides, as before.
- **SAMESTRENGTH537:** the reference's own correction is applied to a matched lens at the strength it has for the finished white.
- **TOGETHER537:** a crowd of similar colours counts less in a match, and the two lights of a match are held together, so that a colour one of them saw helps the other. **Matches made before are worked out again once, from the colours that were kept
  with them. No new lens setup is needed.** The old numbers stay in the record.

There is no switch: these correct faults. Nothing depends on the phone's maker or model.

In the photo's JSON: `sameView537` (how alike the views were, how many places were compared, and how far each half was off), `daylight537`, `turned537`, `lightKelvin537`, and in a match `together537` and `numbersBefore537`.

## Checks

- The four RAW photos of 12:54 through this version's own code, with their viewfinder pictures taken from the RAW files, against the photos as 5.36 had made them. The same surfaces in the finished pictures, difference from the main camera's photo (CIELAB):

| | White and grey, blue-yellow | White and grey, mean difference | Warm colours, blue-yellow |
|---|---|---|---|
| 69 mm | −4.2 → −1.6 | 4.6 → 2.1 | −4.6 → −3.8 |
| 95 mm | −4.3 → −1.3 | 4.5 → 2.3 | −4.4 → −3.6 |
| Ultra-wide | +1.0 → +0.8 | 2.2 → 2.1 | +5.9 → −1.3 |

  Part of what is left comes from brightness: each lens meters its own view, so the 95 mm photo is 16 units of lightness darker on these surfaces, and darker colours are weaker. The main camera's own photo comes out as before.
- There the comparison found 1,254 (69 mm) and 559 places (95 mm) that both lenses show, and said daylight, 1.00 of 1. With the photos of 10:02 it said 0.98 for the 69 mm and gave no answer for the 95 mm, because the two views were not alike enough (0.60, at least 0.90 is asked). It takes 1 to 7 ms on a computer.
- Matches worked out again, on surfaces they had not seen (middle difference in CIELAB, daylight and lamp numbers half and half): 69 mm 1.25 → 1.13, 95 mm 1.44 → 1.27, ultra-wide 2.37 → 1.40. The ultra-wide's daylight half alone: 3.87 → 1.51.
- 41 setups in front of poor scenes, judged on a colour card: lamp half 1.48 → 1.24, daylight half 1.15 → 1.23 (the one figure that got slightly worse).
- `LensSameView537Test` (25) with two made-up phones, one of them with another maker's sensors and calibrations: daylight as warm as a lamp and the other way round, light of both kinds, aim and zoom a little off, other views, plain walls, clipped
  places, RAW of every pattern, and what reaches photo and viewfinder.
- 2,404 unit tests in one process, as CI runs them.
- The golden pictures: 60 of the 67 M9 and Monochrom ones and 71 of the 76 M10-R ones without a matched lens are the same pixel for pixel. The other 12 have a made-up match, which has slightly other numbers now, and were pinned again. The largest difference that the match leaves between the two lenses
  on the chart: M9 Auto 1.1 code values (1.3 before), M9 Tungsten 5.2 (5.1), M10-R Daylight 6.1 (6.2), Monochrom with the red filter 0.5 (0.6), against 69, 65, 27 and 30 without a match.
- 107 faults planted one at a time in the new code, each of which made a test fail.

## Limits

- **Not tried on a phone.** The figures come from the photos of 5.35 and 5.36, one room and one phone; everything else is made up. On the phone M9 mode compares viewfinder pictures, from which the phone's own colours and tone curve are taken out again. Here they came from the RAW files.
- About 2% too little yellow will stay in the telephotos: the phone's own correction for the edges of the lens has a tint of its own that differs from lens to lens and photo to photo. The comparison measures it as well (`offDay`: 2.4% in red and 1.7% in blue for the 69 mm, 2.8% and 2.4% for the 95 mm, close to what the surfaces say). It is only
  recorded for now. Whether the viewfinder's pictures show it as exactly as the RAW files do has to be seen on a phone first.
- Each lens still meters its own view.
- M10-R mode still reads the light through each lens by itself when nobody has measured the reference, so there the comparison only reaches M9 mode. The colours agreed all the same in the made-up phone.
- A match that knows only one light gains nothing from the comparison. One that came from a shared file has no colours with it and keeps its numbers.
