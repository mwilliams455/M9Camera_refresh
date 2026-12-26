# M9Cam 5.08 · M9's viewfinder has the photo's white in near darkness

Based on 5.07. Version code 27521. No new switch (`M9VIEWFLOOR508`). M9 viewfinder only: how a photo's own white is worked
out is not touched, nor are M10-R and Monochrom.

## Why

In a room at night (test phone, Xiaomi 15 Ultra, main camera, 50 MP, EV100 -5.5) the viewfinder looked yellow-green, and stayed so
with **Take out a green cast (test)** on. Every photo's JSON carries a 32x24 copy of what the phone delivered to the viewfinder. In five
photos of that room the darkest cells read R 26, G 14, B 26 in 8 bits: a purple floor. The phone amplifies its preview there 16 times
(`postRawBoostRemoved` 1600), and the floor with it. It had three effects:

1. `M9LIVEDISPLAY471` removes such a floor from the display, but counted a cell as dark only up to 0.006 linear. The floor was at
   0.0127, so no dark cells were found and nothing was removed.
2. The grey search on the preview read almost no green, -0.04 to 0.02 stops, where the RAW had 0.15 to 0.23. So the green cast switch
   corrected the photo and not the viewfinder.
3. The same search read a warmer light than the RAW did, so a lamp white came in at 0.63 to 0.71 of its strength. The photos used
   0.24, 0, 0, 0 and 0. Computed by the app's own formula, that white agrees with the one each viewfinder recorded, to 0.02 stops.

## What it does

- **Limits of the floor.** Above 4x they grow with the phone's amplification: from 0.006 dark and 0.003 removed at most, to 0.024 and
  0.012 from 16x. Up to 4x they are what they were.
- **Reading the light.** In near darkness (none of it at 4x, all of it from 16x) the grey search runs with that floor out. Until the
  floor has been measured, about a quarter of a second, the reading waits. The scene brightness is read as before.
- **Lamp check.** With the floor out the reading is still 9 to 38 mired warmer than the RAW's, 22 on average. So in near
  darkness 20 mired come off before a lamp is believed.

## Measured

Green read in the five viewfinders with the floor out: 0.14, 0.17, 0.20, 0.21 and 0.22 stops. In the RAWs: 0.15, 0.18, 0.22, 0.22 and 0.23.

The display maths was rebuilt outside the app and agrees with the copies the phone recorded, 0.4 of 255 on average and 3 at most.
Difference between the viewfinder's white and the photo's, red and blue in stops:

| Photo | 5.07, green switch on | 5.08, green switch on | 5.07, off | 5.08, off |
|---|---|---|---|---|
| 1 | +0.11 +0.19 | +0.04 -0.03 | 0.00 +0.07 | +0.07 -0.01 |
| 2 | +0.10 +0.25 | +0.01 +0.01 | -0.07 +0.08 | 0.00 0.00 |
| 3 | +0.13 +0.31 | +0.01 0.00 | -0.07 +0.11 | 0.00 0.00 |
| 4 | +0.14 +0.31 | 0.00 0.00 | -0.07 +0.11 | 0.00 0.00 |
| 5 | +0.15 +0.32 | 0.00 0.00 | -0.05 +0.12 | 0.00 0.00 |

Photo 1 is the one whose own white had some lamp in it.

- 23 other scenes, darkened to three levels around this one with the measured floor and noise added: the display comes closer to
  the true picture in every one, from 4.7 to 1.8 CIELAB units on average.
- The same scenes relit by lamps measured in real rooms: lamps 38 and 42 mired warmer than the phone's white are still recognised. For a
  weak one, 20 mired, the lamp white can come in partly or not at all. The white's error falls from 0.20 to 0.47 stops to 0.14 to 0.23.

**Exposure.** The M9 meter reads the preview through the viewfinder's white. In the five photos the new white moves that reading by 0.05
stops with the switch on and 0.01 with it off.

Each photo's JSON gains `boostRevision`, `previewBoostLastPanel` and `darkestLinearLimit` under `liveDisplay471`, and `liveNearDark508`
under `m9LampWhite419`.

## Not settled

- Not run on a phone or a GPU here. All five photos are of one room, at 50 MP and at 16x. Nothing was recorded between 2x and 16x.
- With the green cast switch off the viewfinder shows the green the photo has, as it should.

## Checks

`M9LiveDisplay471Test` goes from 7 to 12 tests, `M9LampWhite419Test` from 12 to 15, `M9GreenLean504Test` from 18 to 19, and
`M9LampWhiteProbe508Test` (2) is new. 29 of 29 planted faults are noticed. The golden renders of M9 colour, Monochrom and M10-R are unchanged.
