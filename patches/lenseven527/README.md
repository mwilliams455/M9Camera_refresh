# LENSEVEN527: a lens match also evens out white balance and brightness (5.27)

5.26 lets the owner match one lens to another with two photos of the same thing, so that both see colours alike. Two differences were left: each lens has an
automatic white balance of its own, and the M9 meter reads the phone's finished viewfinder picture, which may be processed differently for each lens.
The same two photos can tell both.

Nothing changes for a lens that has not been matched, or for the reference lens.

## White balance

A match already finds the white under which the second lens's photo looks like the reference's (`whiteRed` and `whiteBlue`, stored since 5.26). Its distance from
the phone's own automatic white is now taken as a step for every automatic white of that lens:

- It is applied where the phone's white enters the app, so the photo, the RAW file, the viewfinder and the light that presets and the M10-R selector start from all agree, in all three modes.
- A white that somebody chose is never moved: with the phone's automatic white balance off, the frame keeps what it says.
- With a daylight and a lamp match, each counts in its own light, and they blend in between. The light is judged by the corrected white, not by the one that is off.
- Matches made with 5.26 have the step already.

Two photos of one scene taken by one lens within seconds have automatic whites 0.0 to 0.5% apart, 1.5% at most, in the test photos. So a step of one percent may be chance. It is too small to see.

## Brightness

Only for the M9 meter: M9 mode, and Monochrom with **Meter like M9 mode**. For each of the two photos the app compares what the meter asked for with what the RAW
then holds. The difference between the two lenses is what the second one's viewfinder picture reads too bright or too dark, whatever their angles of view are.

- Both match photos have to be taken in M9 mode, on Auto, without zoom or flash, with the meter at rest and inside its range. Otherwise the app says that brightness was not compared.
- Less than 0.15 stop is left alone, the step that the meter itself ignores. More than 1.5 stops is not believed, and the app says so.
- The meter's own allowance is moved by the difference, and the viewfinder with it. Monochrom's own aids and its tap to expose follow too.
- Exposure in M10-R mode, and Monochrom's normal exposure, follow the phone's own metering. That is left as it is: from scene to scene the phone's choice moves by about two stops, so two photos cannot tell a lens's share.

One lens cannot be judged from one photo either. In the four test photos with the meter at rest and inside its range the main camera's RAW came out 0.0 to 1.0 stop darker than
its viewfinder picture suggested, depending on the scene. That is why only two photos of the same thing are compared.

## Settings

The two follow a match, not the switch **Correct lens colours**, which is for colours only. The match shows both results before it asks whether to keep it. Removing the match undoes them.
Matches from 5.26 have to be made again, in M9 mode, for the brightness.

## How well it works

Finished pictures of the golden check's chart, taken with a made-up second lens that also has an automatic white of its own, 5% off in red and 4% in blue. The largest
difference of any patch in any channel, of 255:

| | No match | Match |
|---|---|---|
| M9, Auto and Tungsten | 68.8 and 65.3 | 1.3 and 5.1 |
| M10-R, Daylight | 27.0 | 6.2 |
| Monochrom, red filter | 29.7 | 0.6 |

5.26 leaves practically the same when the two whites agree from the start (1.2 and 4.9, 6.1, 0.6), so the white adds nothing to what is left.

## Not checked

- **No real second phone lens yet.** All second lenses here are made up.
- How steady the brightness comparison is between two real photos of the same thing. Until there are some, a small correction may partly be chance. The app shows its size before anything is kept.

## Checks

- `LensEven527Test` (14): every automatic white, chosen whites, two lights, the viewfinder of a phone with a finished picture, the store, the measurement and every reason to say nothing, and that no new code reads the phone's white directly.
- `LensMatchSession526Test` (12), `LensMatchFeedback526Test` (7), `M10RLensMatch526Test` (12), `M9PlainMeter471Test` (9), `M9LiveDisplay471Test` (13), `MonoM9Meter503Test` (17): one new test each. `MonoPlanObservationTest` (38): one test extended.
- Golden render: five new pictures. All earlier pictures are unchanged.
- 2,122 unit tests. 53 planted faults, one at a time: each is caught by these tests.
- No native code changed.
