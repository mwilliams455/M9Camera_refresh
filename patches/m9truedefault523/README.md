# M9TRUEDEFAULT523: M9 colour correction on, Tungsten guard off, no lamp warmth in daylight (5.23)

Three changes to M9 mode. M10-R and Monochrom are untouched, and so are brightness and RAW files' picture data.

| | Up to 5.22 | 5.23 |
|---|---|---|
| **Correct the main camera's colours** (`M9PHONECOLOUR521`, `M9TRUELIGHT522`) | A test, off | On, with the switch to go back |
| **Tungsten guard** | On | Off, with the switch to have it |
| Warmth kept under lamps (`M9LAMPWHITE420`) | Could also be added in dim daylight | Not in light that a measured lens knows to be daylight |

## 1. The colour correction is on by default

Under lamps it was judged on the phone and liked. In daylight three of their photos, developed from RAW
both ways, show what the chart had shown: grass turns 8 degrees from emerald to a natural green at the same strength, dry grass gets 9 % weaker, sky 2 to 7 %
weaker, greys and brightness stay. On the chart leaf green goes from 9 degrees too blue to the real M9's hue (`patches/m9truelight522/README.md`).

It still acts only on a camera whose lens has been measured. On any other the switch changes nothing.

A face in low sun through a window, taken on the phone with the switch on: its RAW developed both ways has skin 3 to 4 degrees more golden and 3 % weaker
with the switch on (hue 50 to 58, where the real M9's lamp-lit portrait below has 53), a green toy 10 degrees less blue, and the same brightness. A face in
full daylight is still to be judged. That is why the switch stays.

## 2. The Tungsten guard is off by default

In lamp light the guard takes 25 % off yellow and 16 % off green in the finished colours. It dates from before the app had a model of the M9's sensor, and
kept lamp-lit photos from going yellow. Its effect is the opposite of the correction above: skin turned 9 to 13 degrees back to red.

A real M9 has nothing like it. Imaging Resource's lamp-lit portrait (`M9INBI0160`, ISO 160) is there as the camera's RAW and its JPEG. That RAW through
the app's M9 steps, against that JPEG, over 14,667 even patches of 12 x 12 pixels (copyrighted, measured only, not in this repository):

| Lab hue, chroma | Real M9 | App, guard off | App, guard on |
|---|---|---|---|
| Skin | 53, 26.5 | 51, 26.4 | 39, 23.8 |
| Orange-yellow | 64, 22.9 | 62, 22.6 | 49, 19.5 |
| Yellow | 94, 13.8 | 90, 13.2 | 81, 9.9 |
| Yellow-green | 123, 13.7 | 123, 12.9 | 124, 9.7 |
| Green | 159, 15.4 | 159, 15.1 | 160, 12.5 |
| Mean difference (CIEDE2000) | | 1.1 | 3.6 |

It agrees with the chart test of December 2026 (`docs/notes/M9_SENSOR_KAF18500_NOTES.md`, "Tungsten guard on top of the 4.16 switch"): 5.0 without, 6.3 with.
On this evidence the guard could go altogether. That is a separate decision; here only its default changes.

## 3. No lamp warmth in daylight (`M9LAMPDAYLIGHT523`)

A real M9 leaves some warmth under lamps, so below EV 8 to 10 the app keeps some when it reads the light as warmer than the phone does. It looks for greys to
read the light from. A conifer with dry grass at sunrise, EV 7.5, passed for grey under a warmer light, and the photo got 26 % of the lamp warmth: a grey 2 % more
red and 4 % less blue. The M9's own estimator (`M9AUTOWHITE424`), which takes over in brighter light, would have gone the other way for that photo: 3 % less
red and 5 % more blue. Two photos of the same minute got none.

Where the lens has been measured the app knows which light it is. On some 70 different photos with a record at hand, in any mode:

| Light | Read through the lens |
|---|---|
| Lamps, some with a second light | 2840 to 3520 K |
| A dark window by street light and a lamp | 3790 to 3980 K |
| Low sun through a window | 4020 K |
| Other daylight, from window light to deep shade | 4150 K and up |

The warmth is whole up to 4000 K, gone from 4400 K, and fades in between. No lamp-lit photo changes. On another lens nothing is known, so nothing changes.

Low sun through a window is as warm as some lamps, and that photo keeps 99 % of the step. It is better for it: developed without, its white
duvet turns yellow-green (Lab hue 96 instead of 84), because the step also takes out some of the phone's green.
Photo and viewfinder use the same rule. JSON: `m9LampWhite419.daylight523`, and the reason `daylight_by_measured_lens`.

## The switches have new names inside

Opening a settings screen stores every switch as it stands, and the main one is read on the first start. So nearly every phone holds "on" for the guard, and many
"off" for the correction, though nobody touched them, and a new default would never arrive. The keys are now `pref_m9_phone_colour521_v523` and
`pref_m9_tungsten_guard_v523`; the old ones are not read any more. Somebody who had set either by hand has to do so again.

## Limits

- The daylight rule rests on one lens's readings. Cool white household LEDs of 4000 K keep the warmth; "daylight" LEDs of 5000 K and more now count as
  daylight.
- One real M9 portrait, one incandescent light, the camera's Incandescent white.

## Checks

- `M9LampDaylight523Test` (8, new): the conifer's own numbers with and without the measured lens, nine lamp-lit photos bit for bit as before, the fade without a
  jump, coloured light, an unreadable registry, the other reasons, the viewfinder, the record.
- `M9PhoneColour521Test` (17, one new): both defaults, on a new installation and with the old names stored; both settings screens.
- `M9TungstenGuardTest` (4, one new): off unless switched on, also for a render that was given no settings.
- Golden render: the 48 pins of 5.22 are rendered with the guard on, as they were, and are unchanged. Four `default523` cases leave both switches alone.
- 21 planted faults, one at a time: each is caught by these tests.
- No native code changed.
