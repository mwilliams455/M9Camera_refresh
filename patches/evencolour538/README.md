# EVENCOLOUR538: the tint that a scene puts into the phone's lens shading map is taken out again (5.38)

With 5.37 white things were still 1 to 3 units (CIELAB) bluer in a matched telephoto than in the main camera's photo. The telephoto was not the one that was wrong.

## What was measured

Every photo comes with a map of how much each place of the picture has to be brightened, for red, green and blue by themselves, so that edges are neither darker nor of another colour than the middle. What a lens needs there does not depend on what is in front of it. On the test phone the map does:

- 36 photos of the main camera have 31 different maps. In the same light the colours of two maps are typically 1.6% apart, and 4.9% at the worst place.
- In a kitchen with a window the map made the middle of the main camera's photo about 3% redder and 4% less blue than its usual one, against the edges. A telephoto shows only that middle.
- The same surfaces in photos of the 69 mm, the 95 mm and another maker's camera say that this is not in the scene: in eleven pairs of photos, .5 to 1.05 of a map's departure from its lens's usual one was an error.

Other phones do the same. Google's [HDR+ burst photography dataset](https://hdrplusdata.org/) (Hasinoff et al. 2016, CC BY-SA) has the map of every photo. From 1,034 of its photos, those of people who had taken at least eight:

| | Phones | Photos | Two photos in the same light are apart by | With this step: distance from the lens's usual map |
|---|---|---|---|---|
| Nexus 5 | 2 | 45 | 0.0% | almost never in use |
| Nexus 6 | 9 | 198 | 2.8% | 1.9% → 0.6% |
| Nexus 6P | 4 | 96 | 2.2% | 1.5% → 0.5% |
| Pixel | 4 | 73 | 2.4% | 1.7% → 0.5% |
| Pixel XL | 6 | 144 | 2.7% | 2.0% → 0.6% |
| Test phone, main camera | 1 | 36 | 1.6% | 1.1% → 0.4% |

So one kind of phone has a map that only follows the light, and the others have one that also follows the scene. All of them have processors of one maker; nothing is known about others. That the usual map is the right one was only checked on the test phone.

## What it does now

- The app compares each photo's map with the usual one of that lens and takes 85% of the difference in red and blue out again, before the map is used. The brightness (green) and the mean colour stay the phone's.
- **For the measured main lens** the usual map is in the lens registry (`usualShade538`, the mean of its 31 different maps). It counts for that very sensor only, since makers measure the shading of every single phone.
- **For every other lens, on any phone,** the app learns it from its photos: nearly equal maps count once, only photos in a similar light and at the same aperture are compared, and nothing is changed before there are three different ones. A map that only follows the light stays as it is. What is further from the usual than anything seen here (4.5%) is taken for another kind of map and left alone.
- It reaches the photo in all three modes, its RAW file, the noise step of the RAW file, the spot white balance, the lens setup and the comparison of two lenses' views (SAMEVIEW537).

There is no switch: this corrects a fault. Nothing depends on the phone's maker or model.

In the photo's JSON: `evenColour538` with `state` (`MEASURED_LENS`, `LEARNED`, `TOO_FEW_SCENES`, `FAR_FROM_THE_USUAL`, `NOT_USABLE`, `UNAVAILABLE`), the number of scenes, and the tint. This tells whether a lens does it at all: on one that does not, the app never finds three different maps in a similar light and stays at `TOO_FEW_SCENES`. Elsewhere `tintMean` says how strong the tint of the photo was.

## Checks

- Four RAW photos of one kitchen, taken within 20 seconds with the four lenses, through this version's own code. The same surfaces in the finished pictures of M9 mode, all colours, difference from the main camera's photo (CIELAB), 5.37 → 5.38:

| | Places | All colours, mean difference | White and grey, mean difference | White and grey, blue-yellow |
|---|---|---|---|---|
| 69 mm | 765 | 2.7 → 1.8 | 2.1 → 1.2 | −1.6 → 0.0 |
| 95 mm | 734 | 3.8 → 3.0 | 2.3 → 1.6 | −1.5 → +0.1 |
| Ultra-wide, middle of its view | 2,454 | 4.7 → 5.3 | 1.9 → 2.9 | +0.5 → +2.0 |

  Only the main camera's photo changed: the others were the first photos of their lenses, so nothing was known of their usual maps.
- **Why the ultra-wide moved away:** its own map has the tint too. In the RAW files, with the phone's maps, the middle of the view that both lenses share differs from its edges by 0.4% in red and 0.9% in blue. With only the main camera's map made even it is 1.8% too red and 1.5% too little blue (2,094 places). This should go once the ultra-wide has its three scenes; that has not been seen yet, since there was one photo of it.
- The learning by itself, on the 36 maps of the main camera in random orders as if nothing was registered: 1.2% from the usual map before, 0.4% after. Made-up phones whose map only follows the light keep it, with up to 10% of change in the corners.
- 52 planted faults, each found by a test.
- Reference pictures: the 67 of M9 and Monochrom mode and the 76 of M10-R mode are unchanged. Five new ones have a tint in the phone's map. In M10-R mode with a fixed white the chart was off by 4.1 code values with the phone's map and is by 0.6 now.
- The whole suite in one process, as on GitHub: 2,435 tests, no failures. 31 of them are new. Two older ones were adapted, with the same expectations: `LensSameView537Test` uses a real shading map in place of a stand-in that only answered some calls, and `M9Beside509Test` hands the map on as the renderer now does.

## Limits

- **Not tried on a phone.** The figures come from the RAW photos of earlier versions.
- The viewfinder's picture is made by the phone with its own map, so it keeps the tint.
- A telephoto or ultra-wide gets nothing before it has taken three photos of different scenes in similar light. Until then it can be a little further from the main camera than with 5.37, where both had the same tint. A lens that has only seen scenes with the same tint learns that tint as usual.
- Lens setups made before 5.38 were measured against main camera photos that still had the tint. They stay valid; a new setup would be a little more exact.
- The phone changes the brightness part of the map too, mostly with the amount of light: it lifts the corners by 2.1 to 2.3 stops in good light, mostly by 1.2 to 1.3 in dim rooms and by 0.7 in the dark, where more would show noise. That is left as it is.
