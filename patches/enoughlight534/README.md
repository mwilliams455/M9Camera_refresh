# ENOUGHLIGHT534: a lens setup makes sure that there is enough light (5.34)

Phones have lenses with much smaller sensors than the main one, behind smaller openings. In a dim room their photos have more noise than colour. A setup then asked for more colours, which did not help, or matched the lens badly. A lens that
came out much darker than its ISO and opening promise was refused with "The light changed between the photos".

## What it does now

- **While aiming**, the light each lens will get is worked out from the viewfinder of the first one, the openings and the sizes of the sensors. If it is too little for one of them, the screen says "More light needed" and "Too dark for the
  95 mm lens. Go nearer to the lamp, or turn on another one." (or to a window, by day). The setup can be started all the same: this is only a hint, because it relies on what the phone says about its sensors.
- **After each photo** the noise in it is measured. Too much, and the reason given is "It was too dark to compare the colours. Use more light and try again." That lens is left out; the others are kept. If the first photo of the reference is
  too dark, the setup ends there.
- **In a setup, a lens may look any amount darker than expected.** Whether the light changed is known there from the reference, which is photographed first and last. In a match by hand, more than three times still counts as another light.
- A match by hand names a photo that is too dark, too.

**Send the last setup's numbers** holds `clearness534` for every photo: as measured, and as the exposure let expect.

## How the light in a photo is measured

The two green pixels of a group of four see the same light, so what differs between them is noise. In squares of 20 by 20 pixels of the small picture that is compared, the level of green is divided by the noise of green; the middle square
counts, and clipped ones do not. This uses nothing the phone says about itself, so it works for any maker's camera.

Fine detail can look like noise. If the exposure had nine times the light needed, by ISO and sensor size, that is what it is taken for.

## Where the limit comes from

RAW photos of a colour card from two cameras, one of them made darker step by step: down to 100 electrons in a white place, exposed up to six times too short, with the noise of reading and 10 bits. Difference left on the card, for 30 such pairs:

| Green over noise | Difference left | Without a match |
|---|---|---|
| above 6 | 1.0 to 1.5 | 3.3 daylight, 4.9 lamp |
| 5.4 to 6 | 1.1 to 2.1 | |
| below 5.3 | 2.1 to 2.6 | |

The limit is 6. The phone photos of the same card that were not darkened had 112 in daylight and 38 under a household lamp (ISO 1000, 1/29 s, f/1.6), so ordinary indoor light is far from it. A lens with a small sensor behind f/2.4 would get
about 10 in that room.

Averaging several photos would allow darker rooms. It was tried and works, but more light is simpler and better.

## Checks

- `LensLight534Test` (11): the noise in RAWs with a known number of electrons, in all four colour patterns, with clipping, falling light, fine detail and uneven greens; the light to be expected, against the two real photos; whole setups in
  which one lens or the reference is too dark, on two made-up phones; and a lens that looks six times darker or brighter than it should.
- `LensSetupScreen530Test` (13): the hint while aiming, which does not block, and the reasons afterwards.
- 2,310 unit tests in one process, as CI runs them.
- Reference pictures: all 143 are the same bit for bit.
- 76 faults planted one at a time in the new code, each of which made a test fail.
- The app's own code, on the darkened card photos, reads the same figures as the research script.

## Limits

- **Not tried on a phone.** The dark photos were calculated from bright ones.
- A RAW whose black level is reported wrongly misleads a match when the photo is dark. Off by 1 in 2,000 at a quarter of the usual exposure, a lamp match became worse than none (5.1 against 4.9). The noise does not show that, and normal exposures of
  scenes with a bright spot are as dark, so nothing is refused for it.
- The hint takes a normal exposure and photos of up to 1/30 s for granted. A phone that exposes its long lens for a shorter time gets less light than it says.
