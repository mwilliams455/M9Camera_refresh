# METERANSWER536: M9 photos get what the meter asks for, and a telephoto the finished white of the main camera (5.36)

Two photos of one scene, one with the main camera and one with a matched telephoto, still differed after 5.35. Brightness was the larger part of it and white balance the smaller one. This version corrects a fault behind each.

## What was measured

One kitchen, three RAW photos within 13 seconds in M9 Auto: main camera, 69 mm and 95 mm.

| | Main | 69 mm | 95 mm |
|---|---|---|---|
| Photo against what the M9's own meter had asked for at that moment | −0.24 stops | +0.26 | +0.16 |

- The step that smooths the meter accounts for the whole miss in each of them. Of the last 18 M9 photos, 8 were off by more than 0.15 stops, the worst by 0.26. In 11 Monochrom photos it was 0.08 at most.
- Fourteen surfaces that both photos show were compared in the finished pictures. Mean difference between the 69 mm photo and the main camera's: 15.4 (CIELAB). With the brightness corrected alone it is about 9, with the white alone about 14.

## What was wrong

**Brightness.** The smoothing (`M9MeterTiming1A`) did not smooth the M9 meter's reading. It followed another meter, the middle tone of the viewfinder, and learned over many seconds how far that lies from the M9's. In a new view, or on another lens,
the distance is another one, and until it had been learned again the photo was too bright or too dark by up to a quarter of a stop. Two photos could be off in opposite directions.

**White.** Since 5.35 a telephoto keeps the light that the main camera read. M9 Auto then goes on from there: it takes out part of a lamp's colour, and in bright light it has an estimate of its own. The telephoto still made that decision by itself,
from its own small view. In the kitchen the main camera had taken out some of the lamp's colour and both telephotos had not, so they came out bluer.

## What it does now

- **METERANSWER536:** where the M9's meter decides the exposure (the ordinary rule and the one for backlight), its own answer to each viewfinder reading is what gets smoothed. That answer is an exposure and needs no other meter beside it. The rhythm
  is as before: a reading every fifth of a second, the last four weighted 4:2:1:1, small changes ignored. After a lens change the first reading counts at once. Exposure compensation, the limit in near darkness, exposure lock and values set by hand
  are as they were. Monochrom keeps its own timing, and M10-R mode plans its photos' exposure in its own code.
- **KEEPSWHITE536:** a telephoto that keeps the main camera's light takes over what M9 Auto made of it there as well, in the photo, its RAW file and the viewfinder. When it lets the light go, it goes over to its own decision together with the light.

There is no switch: both correct faults. Nothing depends on the phone's maker or model.

In the photo's JSON, `meterTiming356` says whether the meter's answer was followed (`followsMeterAnswer536`), and `sceneWhite426.kept536` holds the white taken over.

## Checks

- The three RAW photos through this version's own code, each at the exposure its meter had asked for: mean difference between the 69 mm photo and the main camera's 6.7 instead of 15.4, in brightness +4 instead of +13.
- `MeterAnswer536Test` (19): changes of view, lens and light, pans, the phone's exposure wandering, gaps, readings that come late or from another lens, backlight and back, near darkness, compensation, values set by hand, and rules without an answer.
- `LensKeepsLight535Test` (30, six new) and `KeepsWhite536Test` (5), the latter through M9 Auto itself, from the main camera's viewfinder to the telephoto's viewfinder, photo and RAW white.
- 2,366 unit tests in one process, as CI runs them.
- Reference pictures: all 143 are the same bit for bit.
- 65 faults planted one at a time in the new code, each of which made a test fail.

## Limits

- **Not tried on a phone.** The figures come from the photos of 5.35, rendered again.
- Each lens still meters its own view, as a real M9 would. A telephoto that shows a dark thing alone still gets a brighter photo than the main camera.
- The meter reads the viewfinder, and a photo can still differ from that by about 0.2 stops. This is not corrected here.
- Some blue is left in the telephotos: the phone's own correction for the edges of the lens has a tint of its own that differs from lens to lens and photo to photo (about 2% in red and blue), and the rest is left over from matching the lens.
