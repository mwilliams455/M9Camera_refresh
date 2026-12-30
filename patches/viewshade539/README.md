# VIEWSHADE539: the viewfinder teaches a lens's usual shading map as well (5.39)

5.38 takes the tint of a scene out of the phone's lens shading map, once it knows what that lens's map usually is. For the measured main lens it knows that from the start. Every other lens needed three photos of different scenes in similar light first. A lens that is seldom used, as an ultra-wide, would wait long for that, and until then its photos have a tint that the main camera's no longer have: 2.9 instead of 1.9 units (CIELAB) between their whites in one kitchen.

## What it does now

The app already asks the phone for the shading map with every frame of the viewfinder. About twice a second it now looks at the one of the lens in use. Somebody who looks for a picture points the lens at several things, so three different maps are often there before the first photo.

A map from the viewfinder counts only

- when it has settled: it is still the one of the look before, in the same light;
- when no map nearly like it is there yet, at most one every two seconds;
- **once a photo of that lens has had the same map as the viewfinder at that moment.** A phone may make the two differently. The app compares them with every photo: less than 0.6% apart means the same, more than 1.2% means not, and in between, or while the viewfinder's map was still changing, the last answer stays. The photo that gives the first answer already profits.

At most 24 maps are kept for each lens. If there are more, the older one of the two that are most alike goes, so one afternoon does not push out all other light. The measured main lens learns nothing: its usual map is in the lens registry.

This is the same for M9, Monochrom and M10-R mode and for every lens of every phone. Nothing depends on the maker or model. There is no switch, as for 5.38: it only makes that correction start earlier.

In the photo's JSON, `evenColour538.viewfinder539` has: how many looks there were, with and without a map; how far the viewfinder's map was from the photo's (`apart`); whether they count as the same (`same`: `YES`, `NO`, `NOT_COMPARED`); how many maps were learned, and how many of them in a light like the photo's.

## Is it enough to learn from what somebody looks at within a minute?

Such scenes are often alike, so they could have the same tint, which would then be learned as usual. Checked with maps of photos: three different ones of one session teach the usual map, which is then used on photos of other sessions. How far the maps are from the usual one, before and after:

| | Before | After | Photos that got worse |
|---|---|---|---|
| Test phone, main camera, 36 photos | 1.18% | 0.68% | 11% |
| 20 other phones, from Google's [HDR+ burst photography dataset](https://hdrplusdata.org/) (Hasinoff et al. 2016, CC BY-SA) | 1.35% | 0.73% | 1% |
| The same phones, used within that same session | 1.40% | 0.93% | 4% |

With eight different scenes the test phone's main camera is at 0.42%. So three scenes take out less than half of the tint, and it gets better with use.

## Checks

- The whole suite in one process, as on GitHub: 2,463 tests, no failures. 28 of them are new; an older one now also checks that the viewfinder's frames arrive.
- 58 planted faults, each found by a test. Four were only found after the tests had been made stricter.
- Reference pictures: the 70 of M9 and Monochrom mode and the 78 of M10-R mode are unchanged.

## Limits

- **Not tried on a phone.** Whether the test phone's viewfinder has the same map as its photos is not known yet; the first photo's JSON will tell. If it has not, everything stays as in 5.38 and the lens learns from its photos.
- The viewfinder's own picture keeps the tint, since the phone makes it.
- This does not touch how M9 Auto judges a lamp's warmth. An M9 leaves some of a lamp's warmth in the picture. In a lamp-lit kitchen the ultra-wide got 93% of that warmth and the main camera 18%, because both were close to the limit where the rule sets in, so whites were 7.5 units (CIELAB) apart. Taking over the main camera's white, as matched telephotos do, was tried on two scenes: it made this one better (red 6.4% too low → 5.6% too high) and the other one worse (0.2% → 5.7%). It is off by the same amount in both, so the match of the two lenses may be the reason: it was made from photos that still had the tint. A new lens setup with this version should show it.
