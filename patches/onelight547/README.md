# ONELIGHT547: a lens matched in one light keeps its colours in the other one (5.47)

The lens setup compares each lens with the main camera, once in daylight and once under lamps (`LENSMATCH526`). Somebody who did it only once had half a match. In the other light it faded out: the lens had the phone's own calibration again, and its white was carried over as if it changed between the two lights the way the main camera's does.

## What the app does now

Two lenses look through colour filters that do not change with the light. So what one of them records of a colour can, to a good part, be worked out from what the other one records, by the same three by three numbers in any light. A match of one light holds these numbers. For each photo and each viewfinder picture the app takes the white that was read, works out what the main camera would have recorded there, and from that the light and the colours.

**A quarter stays with what the app did before.** The relation is not exact, least of all for strong reds. Of 1,200 simulated phones under eleven kinds of lamps, three parts of the match and one part of the phone's own calibration was better than the match alone. No light is read farther than .04 (CIE xy) from where it was read before; a tenth of red is about .01.

**In the very light of the match nothing changes**, and between the two lights it goes over without a step. As soon as a lens is matched in the other light too, none of this is used.

It works both ways, for daylight only and for lamps only, in all three modes, for photo and viewfinder. There is no switch, and nothing in it knows a brand or a model. With JSON files on, a photo's record says so under `oneLight547`, with the white the main camera would have had.

## How much it helps

From RAW photos of the same things through the main camera and three other lenses of one phone, eight scenes, one half of the match left out. The number is the average colour difference to the main camera, CIE Lab after the white was applied:

| | 5.46 | 5.47 |
|---|---|---|
| Matched in daylight, photographed under lamps (17 pairs) | 5.2 | 3.5 |
| Matched under lamps, photographed in daylight (9 pairs) | 4.5 | 4.1 |
| For comparison: matched in both | | 3.4 |

With daylight only, no pair became worse by .5 or more. With lamps only two of the nine did.

These numbers come from a calculation that follows the app's steps. For one lamp-lit scene the app's own code was run on the photos, with the daylight half only. Against the white of the full match, the ultra-wide's was 17% off in 5.46 and is 7% off in 5.47, and a telephoto's 8% and 6%.

## Checks

- The whole suite in one process, as on GitHub: 2,625 tests, no failures. Sixteen of them are new (fifteen in `LensOneLight547Test`, one in `M10RLensMatch526Test`, for every mode).
- One older test changed: `LensShared529Test` compared the numbers of a half match before and after the second half was opened from a file, to nine digits. They are now worked out for each picture, whose white has six digits, so it compares to four.
- 52 planted faults. Forty-nine were found at once. One of the other three could change nothing, so the line it was in was simplified; for the other two a check was added. All are found now.
- Reference pictures: the 72 of M9 and Monochrom mode and the 80 of M10-R mode are unchanged.

## Limits

- **Not tried on a phone**, and measured on one phone only.
- Matching in both lights stays better. The lens setup still asks for both.
- The main camera has to be among the phone's cameras, which it is unless a match came from a file of another phone with a different main camera. Otherwise, and for a white so odd that the numbers give no sense, everything stays as in 5.46.
- A lens that was never matched is as before.
