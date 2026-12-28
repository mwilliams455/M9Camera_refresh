# LENSMATCH526: match a lens to another one (5.26)

Every mode does the same with every phone once a RAW has become colour, so lenses can only differ in that first step. 5.25 corrects it for lenses that have been
measured with a colour card. Hardly anyone owns one. From 5.26 the owner can make two lenses agree without a card: photograph the same colourful, flat, matt
thing with both, a book cover for example, and the app works out the difference by itself.

There is no list of brands or phones in this. It needs RAW, a Bayer sensor and the calibration that Android requires of every phone with RAW.

## How it is used

Settings of each mode, Advanced, Diagnostics and comparisons, **Match a lens**. It explains what to do, lists the matches kept so far with a button to remove each,
and starts a new one. Then the camera says what comes next at the top of the screen:

1. a photo with the main camera, or with any lens that is to be the reference,
2. a photo of the same thing with the other lens, within ten minutes and in the same light.

After about two seconds of work it shows the colour difference before and after, with samples, and asks whether to keep it. Nothing is stored before that. Both photos are saved as always.

One match is for daylight or for lamp light, whichever it was made in, and serves all three modes. A second one in the other light can be added. **Correct lens
colours** (5.25's switch, renamed, on by default) has to be on for the colours to be corrected.

## How it works

1. `LensPicture526`: each RAW becomes a small linear picture without demosaicing, corners evened out by the phone's own shading map.
2. `LensLineup526`: features found in both pictures lay the second over the first (OpenCV, SIFT and a homography).
3. `LensMatcher526`: some hundred small even patches are looked for in both. A patch counts only if what surrounds it looks the same in both pictures, so a finger, a
   reflection or a thing lying in front drops out. Patches of one colour are put together.
4. The same six numbers as in 5.19 and 5.25 are fitted, and the second lens's own white with them, so an automatic white balance that is a little off does no harm.
5. It says no when the photos do not lie over each other, when there are too few colours to be sure of ordinary ones, when the light changed or lies between
   lamp and daylight, or when too much difference is left. Each has its own message.

All lenses of a phone are matched to one reference, so that they agree with each other as well. If one of the two is a measured lens, it is the reference,
whichever was photographed first.

## What a match does in each mode

A frame of a matched lens is turned into the frame its reference lens would have recorded, and then it is treated as one of the reference's own:

- **M9 and Monochrom**: right after RAW becomes colour, before the white balance, so presets give the same as on the reference too.
- **M10-R**: the same numbers, converted to that mode's own mix of the phone's two calibrations. If the reference is a measured lens, the selector gets the
  matched one like a measured one, and the limit that keeps it near the phone's white on unknown lenses (LENS517) ends in the lights of the match.
- What is known about the reference itself, its measured numbers or 5.25's estimate, then applies to both.
- The light is read through the match in both directions: the matched whites read as the lights they were. With one match only, the other light keeps its colours.
  Its tint is read better than before, its temperature is not.

- In the light a match was made in it counts in full, even when that is a dull day or a cool lamp, and in brighter daylight or under warmer lamps too. Between
  daylight and lamp light it gives way to the other match, or to nothing without one.

Without a match nothing changes, on any lens. A lens that is in the registry never uses one.

## How well it works

Colour difference between two lenses of a made-up phone, before and after a match in daylight and one under a lamp: the average of 21 colours, in six lights.
It is the distance in a* and b* with strong colours counting less, taken before each mode's look, and in L* for Monochrom; 1 is hardly visible. Greys are held
equal, as the two lenses' own white balance is not at stake. One phone has the measured main camera. The other has no measured lens, other calibration
lights, matrices, colour pattern and levels. The 1.0 is the Tungsten preset at dusk on that phone:

| | Before | After, in the lights of the match | After, in other lights |
|---|---|---|---|
| M9, Auto, Cloudy and Tungsten | 1.8 to 3.9 | up to 0.3 | up to 0.6, once 1.0 |
| M10-R, Auto | 1.6 to 2.7 | below 0.1 | up to 0.4 |
| Monochrom, no filter and red | 0.1 to 4.5 | below 0.1 | up to 0.6 |

In finished pictures of the golden check's chart, with a second made-up lens and one match in the light of the picture, the largest difference of any patch in any
channel, of 255. The larger ones are single strong colours in their weakest channel, where the looks are steepest:

| | Before | After |
|---|---|---|
| M9, Auto and Tungsten | 61.7 and 64.6 | 1.2 and 4.9 |
| M10-R, Daylight and Tungsten | 28.3 and 39.3 | 6.1 and 0.9 |
| Monochrom, no filter and red | 8.9 and 25.8 | 0.3 and 0.6 |

On real photos, the finding of patches and the fit were tried with the measured main camera and a full-frame camera of another make, from photos of a colour card
lying among other things: 3.3 before, 1.0 to 1.2 after, with the worst of the twelve colours at 2.1 to 2.6. The app was not told where the card was.

A pair of the same cameras under a lamp, in which little but a white door and wood could be seen, is refused for want of colours. That is right: the card in it would have been
left at 2.2 to 2.7, from 4.9. So the lamp side has been tried on made-up lenses only.

## Not checked

- **No real second phone lens yet.** The two lenses of the tests are made up, and the real photos above come from two cameras, not from two lenses of one phone.
- Laying one picture over the other is tried on those photos with a build of OpenCV on this computer. CI's machines lack that part of OpenCV, so its tests put a stand-in in its place.
- How much a phone's automatic white balance differs from lens to lens is not taken out. The match notes it (`whiteRed`, `whiteBlue`), for when there are real ones to look at.
- Brightness is not matched.

## Checks

- `LensMatcher526Test` (8): made-up lenses are found from noisy pictures of a pattern, what is not in both is left out, the edge of a photo, shine on part of a colour, every Bayer order, too few colours.
- `LensMatch526Test` (14): what is stored, damaged settings, one and two lights, full effect in the light of the match, the switches, coloured light, what other lenses get.
- `LensMatchSession526Test` (11): from two RAW frames to a kept match on both phones, and every reason to say no.
- `LensMatchFeedback526Test` (6): the banner, the answer, the settings dialog.
- `M10RLensMatch526Test` (11): the lenses look alike in every mode on both phones, one light, a dull day, a lens with another conversion for lamps, an older registry entry, the estimate, removing, the selector, the limit, the viewfinder.
- Golden render: all earlier pictures are unchanged. Four M9 and Monochrom and three M10-R pictures are new: the chart, taken with a second lens and matched.
- 2,102 unit tests. 59 planted faults, one at a time: each is caught by these tests.
- No native code changed.
