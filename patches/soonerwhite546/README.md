# SOONER546: the white balance settles sooner after a lens change (5.46)

A matched lens keeps the light that the lens before it has just read (`KEEPSLIGHT535`). Which half of its match that light needs, daylight or lamps, is found by laying the two viewfinder pictures over each other (`SAMEVIEW537`). Until there is an answer, the temperature of the light decides.

That answer came late. The views were compared from a second after the lens was opened, twice a second, and the result was then faded in for another half second. A photo got as much of it as the fade had reached. In one ultra-wide photo taken soon after a lens change it was 38%, and a third of that photo's colour error came from it.

## What the app does now

**The views are compared from the lens's first pictures on**, every 150 ms for a second and a half. The reference's view is taken as soon as it has read the light, too, so a quick change back and forth has something to compare with. The two estimates of the white balance that share this sampler still get a picture twice a second: each of their steps goes a fixed part of the way, so more steps would make them faster and less steady.

**A photo has the whole answer, or none of it.** The fade is only there so that the viewfinder does not jump. For a photo the answer also counts when it comes after the shutter, while the photo is being made. The JPEG, the RAW file and the record of one photo are made one after another and always agree: once one of them has been made without the answer, the others are as well.

**A view that is still too dark decides nothing.** Right after opening, the exposure may still be rising, and then more of a picture is black level. In 23 pairs of photos of the same thing, taken with four lenses of one phone, a lens had .44 to 1.40 of the other one's brightness at the same places. For the first second a view needs .4.

**What is tried in the hurry does not count** towards the six comparisons after which the app gives up. Somebody may still be aiming.

It counts for all three modes and for every lens that is matched, on any phone. There is no switch: the same answer comes sooner. With JSON files on, a photo's record says under `sooner546` how long after the lens change it was taken, when the answer came and how many views were compared.

## How much sooner

Simulated, with reports that reach the app .07 to .27 s after their picture and .05 to .15 s for one comparison:

| | 5.45 | 5.46 |
|---|---|---|
| Answer after the lens change | 1.2 to 2.0 s | .3 to .9 s |
| Fade, in a photo | .5 s | none |

Opening the lens itself is not part of these numbers. Nor is the time until the views show the same thing, if the phone is moved.

## Checks

- The whole suite in one process, as on GitHub: 2,609 tests, no failures. Thirteen of them are new (`LensSooner546Test`, `M9SoonerView546Test`).
- Three tests had the old timing written into them and now expect the new one: two in `LensSameView537Test` and one in `M9OwnView542Test` (eight views may wait for their lens's name instead of four). `M9LiveDisplay471Test` compares a passage of source text and no longer minds how far it is indented.
- 52 planted faults. Fifty were found at once. For the other two a check was added, and both are found now: a view that stays dark must decide after one second, and a view in between must not put off the two estimates.
- Reference pictures: the 72 of M9 and Monochrom mode and the 80 of M10-R mode are unchanged.

## Limits

- **Not tried on a phone.** The times above are simulated. How fast the viewfinder's exposure settles after a lens change is not known for any phone, only bounded by the rule about dark views.
- A photo taken before there is an answer is made as before, by the temperature of the light, unless the answer comes while it is being made.
- An unmatched lens, or one with nothing to keep, reads the light for itself, as before.
- Going back to the lens that is the reference changes nothing: it reads the light for itself.
