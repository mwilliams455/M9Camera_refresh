# M9WARMLIMIT540: M9 Auto stays neutral up to the M9's own limit for warm light (5.40)

An M9 on Auto does not turn a household lamp into white. White paper stays a little yellow. Until 5.39 the app copied that with a rule of its own, made from photos: it looked for grey things in the picture, read the lamp from them and left a fixed part of its warmth in, more of it the warmer the lamp. Whether that rule set in, and how far, depended on the greys in view. Two lenses that looked at one kitchen could land on either side of it: the ultra-wide got 93% of the warmth and the main camera 18%, so their whites were 6 units (CIELAB) apart.

## What the M9 does

Its firmware (1.216) has a limit instead. It places every light on a scale by the camera's red and blue in it and holds what is warmer than a line on that scale at the line. Up to there Auto makes white white. Beyond it every lamp gets the white of the light at the limit, so what is warmer than that stays in the picture. The line was in the app already, for the M9's bright-light estimator (`M9AutoWhite424`). By the camera record that the firmware falls back to, its corner is a light of about 3080 K, a little greener than a black body.

## What the app does now

In dim scenes, where M9 Auto starts from the phone's own white:

1. The light behind the phone's white is worked out as for the presets since 5.18: by the registered numbers of a measured lens, by the match of a matched one, by the maker's calibration of any other.
2. That light is placed on the M9's scale. Within the limit the phone's white stays exactly as it is.
3. Beyond it the photo gets the white of the light at the limit, as this lens records it.

So the things in view no longer decide how much of a lamp's warmth stays, except by what they do to the phone's own white. At the limit itself nothing jumps. It is the same for every lens of every phone, for the photo, the RAW beside it and the viewfinder, and nothing depends on the maker or model. A matched telephoto goes on taking over the finished white of the wider lens (5.36). There is no switch. From EV 8 to 10 the M9's own estimator takes over, as before; presets, Kelvin values, M10-R and Monochrom mode are unchanged.

A calibration may have no reading for candle light, or for a strongly coloured light. Such a photo keeps as much of the light's colour as the last light on the way there that can be read, so the white does not jump where the readings end.

The search for greys stays for the brightness of the scene and for the optional correction of a green lean (5.04).

In the photo's JSON, `m9SceneWhite426.warmLimit540` has the light that was read, whether it was held, and which light the white is for.

## Tried on finished photos

Ultra-wide against main camera, whites and greys in both views, by how far their colours are apart (CIELAB):

| | 5.39 | 5.40 |
|---|---|---|
| Kitchen, evening | 6.0 | 1.1 |
| Kitchen, noon | 5.6 | 1.4 |
| Kitchen, night, after a new lens setup | 8.1 | 4.4 |

The third scene was photographed with 5.39 after the others. What is left there does not come from the lamp rule. A match also stores a step for the lens's automatic white (`LENSEVEN527`), measured in the one scene of the setup. The new setup's step is 4.9% in red. Without it the third scene would be at 1.3, and with it the other two would be at 4.3 and 4.8. So that step does not hold from one scene to the next. This version leaves it as it is.

White paper or card under household lamps on the main camera, blue-yellow and green-red (b\*, a\*). A real M9 leaves about +10, +4.4 on a grey card under tungsten light:

| | 5.39 | 5.40 |
|---|---|---|
| Room, 27 December | −4.7, −0.6 | +7.9, +3.3 |
| Paper, 21 December | +15.5, +4.5 | +8.1, +5.6 |
| Card, 26 December | +19.2, +2.8 | +5.7, +2.1 |

The app's code gives the same whites for these photos as the trial they come from, within 0.3%.

## Checks

- The whole suite in one process, as on GitHub: 2,455 tests, no failures. The tests of the replaced rule went with it: `M9LampDaylight523Test`, `M9LampCeiling518Test`, the self-check in `M9LampCheck425Test` (its test of the one-time setup is now `M9AutoSet425Test`) and parts of `M9LampWarmth432Test` and `M9LampWhite419Test`.
- 64 planted faults, each found by a test. Two were only found after tests had been added.
- A test on a simulated phone of another maker showed the white jumping by 5 to 24% where that phone's calibration has no reading. That is how the rule for unreadable lights came about.
- Reference pictures: the 70 of M9 and Monochrom mode and the 78 of M10-R mode are unchanged.

## Limits

- **Not tried on a phone.** Six scenes, all from one phone. Of the telephotos only the 69 mm was rendered, in one scene: 1.6 from the main camera, as before.
- Photos of the main camera under lamps change too: some get warmer, some less warm.
- With two kinds of light in one room, a wall lit by the cooler one can come out slightly blue.
- An unmeasured lens is read by its maker's calibration. If that takes lamps for cooler than they are, the limit sets in late or not at all, and the photo keeps the phone's own white.
