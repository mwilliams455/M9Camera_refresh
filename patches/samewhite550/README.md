# KEEPSWHITE550: matched lenses take over the white of M10-R Auto (5.50)

In M10-R mode, an ultra-wide photo of a room had other colours than one with the main camera, although the two lenses were matched. M9 mode did not have this.

## Why

Since 5.35 a matched lens keeps the light that the lens before it read, and since 5.36 and 5.41 also what M9 Auto made of that light. M10-R Auto has an answer of its own, made from the RAW: it starts from the scene's colours and then corrects itself by what is bright and grey in the picture. Two lenses seldom show the same of that. In five of seven scenes the main camera made that correction; the ultra-wide made it in two. Its white was up to 13 % off in red and 14 % in blue, and its photos were bluer.

## What changed

- **Photos.** A matched lens that keeps the light has the white that M10-R Auto had in the last photo of the lens that read the light, translated by the match. This goes into the picture, the RAW file and the record (`keepsWhite550`).
- **Viewfinder.** The same white, from the first picture after the lens change on. The photo has the white that was on the screen.
- **Without a photo**, the other lens's viewfinder white counts. The photo comes first because the viewfinder's picture has been through the phone's processing and the photo's RAW has not: in 18 photos with the main camera (older versions) the two were mostly within 5 % in red and up to 11 % apart in blue, and at times farther.
- A photo counts as long as the phone still reads the same light (within 4 % in red and blue; above 12 % not at all; some of both in between). It may be finished after the lens change, and it still counts after going back and forth between lenses.
- **It is let go** together with the light, as before: when the light changes, the lens goes over to its own answer little by little.

This holds for every matched lens, wide or telephoto, on any phone. Nothing looks at the phone's name or model. M9 and Monochrom mode, lenses without a match, the lens that reads the light, whites chosen by hand, presets and flash photos are not affected.

## Measured

Seven scenes, each taken with the main camera and the ultra-wide, rendered from their RAW files with the real photo code after a lens change like on the phone. Middle colour difference between the two finished photos, same spots, same brightness:

| Scene | 5.49 | 5.50 |
|---|---|---|
| Room 1 | 4.4 | 1.3 |
| Room 2 | 6.2 | 1.2 |
| Kitchen | 5.2 | 1.2 |
| Room 3 | 4.9 | 1.5 |
| Room 4 | 3.4 | 2.0 |
| Window | 1.9 | 1.9 |
| Room under lamps | 4.3 | 6.4 |

The last one got worse, and its cause is the match, not the white: its lamp half was made in mixed light, and M9 mode is equally far off there. With a lamp half made in that room both ways gave about 3. The remedy is to set up the lenses again under lamps only.

## Checks

- The whole suite in one process, as on GitHub: 2,693 tests, no failures. 23 are new: `LensKeepsM10rWhite550Test` (15) and `M10RKeepsWhite550Test` (8).
- 60 planted faults, all found. Eleven were missed at first, and the tests were extended until each was found. One more was dropped because it changes nothing: it removed a check that only saves time.
- Reference pictures: the 72 of M9 and Monochrom mode and the 80 of M10-R mode are unchanged. None of them is taken after a lens change; the measurements above are.
- `large_raw_check.py` passes. It is now part of the checks before a push, after it stopped the first 5.49 build.

## Limits

- Not tried on a phone. The measurements are of one phone and its ultra-wide; telephotos are covered by made-up lenses in the tests only.
- The first photo after opening the app on another lens has nothing to take over, as before.
- That the main camera's own viewfinder and photo differ a little in white is not changed here.
