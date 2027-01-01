# BETWEEN553: a matched lens in the light between its two matches (5.53)

Photos from the other lenses of a phone came out very slightly greener than the main camera's, in any light that was neither clear daylight nor a lamp. The white they were given had too much red in it.

## The cause

A lens that is matched to the main camera takes over the main camera's white. For this the app read the light from the main camera's white and then worked out what the other lens records in that light. Both steps go through the calibrations that the phone's maker stores for each lens, one for lamp light and one for daylight, each with numbers that put them right.

Those numbers were found in two lights. For a light in between they are blended, and nobody has measured whether the blend is right. In the two lights of the match that does not matter, because the match makes up for whatever the main camera reads. Halfway it does. On the phone the app is tested with, the main camera's two numbers for red are 1.30 and 1.55, and from this the other lenses got up to 4 % too much red. All three had the same excess, which is how the cause was found.

It is not special to that phone. The made-up phone of another maker in the tests, whose lenses have no such numbers at all, was up to 4.8 % off halfway.

## The change

The match also says directly what one lens records for what the other one does, without any calibration. 5.47 already uses this for a lens matched in one light only (`patches/onelight547`). Now it is used between two matches as well:

- Three quarters of the reading come from the match, from its two halves by how warm the light is. A quarter stays with the calibrations.
- In the lights of the two matches nothing changes.
- No light is read farther from where it was before than 0.03 in CIE xy.
- It works in both directions, so white balance presets and temperatures on a matched lens are put right in the same way as Auto, in all modes.
- When the two viewfinders have told which light it is (5.37), that goes on deciding.
- If the two matches were made in lights about as warm as each other (less than 40 mired apart), or the main camera cannot be found, all stays as it was.

- The two halves may have any order: an LED lamp can be colder than the daylight of the match.

Old matches are used as they are. Nobody has to set up the lenses again.

The photo's record has `between553` with the share of the daylight match and the light as it was read before.

## Also

- **Matches from a file.** A file shared by somebody with the same phone names the main camera by its model. The reading through the match (5.47) looked for that very phone's camera, did not find it, and was left out. It now takes this phone's camera of that model, so a shared match says as much about other lights as one's own.
- **No waiting at the start.** To read through the match the app needs the main camera's description. It asked the phone for all its cameras when the first viewfinder picture of a matched lens was drawn. It now uses what it has read at its start anyway, and asks only for a camera that was not there then.

## Measured

How far the handed white is from the one the lens needed, in per cent of red and blue together, over nine scenes photographed with all lenses and the four lens setups made so far:

| Lens | before | now |
|---|---|---|
| Ultra-wide | 2.5 | 2.1 |
| 72 mm | 3.7 | 3.4 |
| 99 mm | 3.6 | 3.3 |

With the newest setup, in a kitchen by a window: the excess of red goes from 5.0 to 3.0 % on the ultra-wide, from 2.7 to 0.5 % on the 72 mm and from 1.0 to -1.0 % on the 99 mm.

**Other phones.** 200 made-up phones of each of six kinds (good, usual and poor calibrations, a main camera with and without numbers of its own, each pair of lenses with different colour filters) in twelve lights: on average 2.8 before and 2.7 now where the calibrations are good, 3.2 and 2.7 where the main camera's reading leans by 3 % between its two lights. In daylight there is no loss.

Another way was better on the test phone and was not taken: blending the ratio of the two lenses' whites. It brought the newest setup to 2.2 to 2.7, but on the made-up phones it was clearly worse under LED lamps (6.8 instead of 4.1).

## What is left

About 2.5 % of red on the ultra-wide. It is the same under lamps and in daylight, so it comes from the match itself. The four setups differ by about as much from each other.

## Tests

The whole suite in one process: 2,764 tests. New is `LensBetween553Test` (15 tests). 42 faults planted one at a time in the changed files are all caught. The fixed reference pictures have no matched lens in them and stay as they are.

`LensShared529Test` and `CameraStartupTest` also check the two points under "Also": that a match from a file reads light as one's own match does, and that the cameras read at the start are handed on.

`LensOneLight547Test.twoMatchedLightsNeedNoGuess` is rewritten: it used to ask that a lens with both matches reads every light exactly as before. It now asks that of the two lights of the matches.
