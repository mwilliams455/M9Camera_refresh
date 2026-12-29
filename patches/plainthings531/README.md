# PLAINTHINGS531: the lens setup works with ordinary things (5.31)

The first setups on a real phone failed for every lens, in front of things with plenty of colour. The comparison only counted patches of one even colour, and ordinary things have hardly any: a rug, cloth, toys
and prints are patterned or rough. This version compares them as they are.

## What was wrong

A patch is a square of 10 by 10 pixels of a small picture. It only counted if its pixels differed by less than 6 %. With the views of four lenses of one phone at a patterned mat, taken from a recording of the
viewfinder, the pictures lay over each other well (770 to 1,049 details agreed), but these numbers of patches were left:

| Lens | Patches before | Patches now | Colours before | Colours now |
|---|---|---|---|---|
| Ultra-wide | 100 | 3,813 | 9 | 184 |
| Telephoto | 2 | 2,683 | 0 | 178 |
| Long telephoto | 1 | 1,347 | 0 | 109 |

With so few, the setup said that the photos could not be laid over each other, or that there were too few colours. Neither was true.

## What counts now

A RAW is linear: a mix of colours reaches both sensors as the same mix. So a patch may hold as many colours as it likes. What it must not do is change when it is hit a pixel further left or right, because the second lens never hits
it to the pixel. A patch counts if its mean moves by less than 12 % when it is shifted by one pixel in any direction (`UNSTEADY`). Only patches right at a hard edge are lost.

The search for each patch in the other picture looks at every second place first and then goes uphill pixel by pixel. It took between 0.1 and 1 s for a lens on the computer this was measured on.

## How sure it has to be

- The six numbers of a lens are held back more, the more the colours contradict each other. What was not seen stays as the phone's maker calibrated it.
  When they agree, it is as before.
- The limit for the doubt went from 1 to 2. It was chosen with 669 poor scenes: random parts of photos of two cameras, with some colours removed. 490 kept to the limit. They left 1.5 of a colour difference of 4.1 on average.
  2 made the difference larger, by less than 0.2. With a limit of 2.25 it would have been 4, by up to 0.57.
- "Enough colours" now appears from three kinds of strong colour. Of 198 such scenes with three kinds, 85 % kept to the limit.

## What it says

- **The photos were laid over each other, but too little could be compared:** hold still, use more light. That used to be reported as photos that do not show the same thing.
- **Too few colours:** it names the ones to add ("More of these colours needed: red, blue"). It looks at red, yellow, green and blue, and names those of which it found nothing strong.
- If the parts of the pictures and the whole pictures both fail, it reports the one that came further.
- **Send the last setup's numbers** now also holds how far a failed comparison came: patches, colours and the size of the pictures.

## Measured

Two cameras, each with RAW photos of one scene with a colour card in it, in daylight and under a lamp. The comparison was not told where the card is. Then twelve colours of the card were used to see how far apart the
cameras still are. A difference of 1 is just visible.

| Scene | Not matched | 5.30 | 5.31 |
|---|---|---|---|
| Daylight, two pairs | 3.33, 3.33 | 1.23, 1.12 | 1.18, 1.09 |
| Lamp, two pairs | 4.89, 4.92 | 2.66, 2.21 (refused) | 1.41, 1.37 |
| Daylight, card covered | 3.33, 3.33 | 5.0, 5.2 (refused) | 1.57, 1.71 |
| Lamp, card covered | 4.89, 4.92 | not measured | 1.37, 1.22 |
| Lamp, card and books covered | 4.89, 4.92 | not measured | 3.20, 3.05 |

The same lens compared with itself leaves 0.28.

## Checks

- `LensMatcher526Test` (13): new are a finely patterned rug in which hardly any patch is of one colour, patches at hard edges, finding every patch to the pixel, colours that contradict each other, and the names of colours.
- `LensMatchSession526Test` (14), `LensSetup530Test` (20): which colours are asked for, a shaken photo, and which of two failures is reported.
- `LensSetupScreen530Test` (11), `LensMatchFeedback526Test` (7): the words for all of it.
- 2,230 unit tests in one process, as CI runs them.
- Reference pictures: 67 M9 and Monochrom, 76 M10-R, none changed.
- 174 faults planted one at a time, in this version's code and in that of 5.30, each of which made a test fail.

## Limits

- The table above comes from two different cameras, not from two lenses of one phone. The views of the mat are frames of a screen recording, not RAWs: they show that the lenses would now be matched, not how good the match is.
- A single hue is still refused, and so are shiny things and things in front of or behind the rest.
- One setup still covers one kind of light.
