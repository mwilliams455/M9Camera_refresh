# M9 lamp warmth refitted on neutral greys (4.32)

Under lamp light, M9 mode's automatic white (lamp white, 4.19 and later) takes its reading of the light from the photo's RAW, then adds back the mild warmth a real M9 left under tungsten. 4.32 changes only how much red and how much yellow that warmth adds. The keep ratio goes from R ×1.1603, B ×0.8754 to **R ×1.1478, B ×0.8472**: a little less red, a little more yellow, about the same strength.

Each photo's sidecar records `warmthRevision` `M9LAMPWARMTH432` inside `m9LampWhite419`, next to `keepRatioRB`.

## Why

A real M9's greys under tungsten (ePhotozine M9 tungsten chart) sit at about a* +4.4, b* +10, hue 66°: amber. The 4.19 ratios were fitted on walls, ceilings and bedding in three lamp-lit phone DNGs whose real colours were unknown, including pale grey-green paint. On truly neutral surfaces they added the warmth at hue 53°, which reads as peach-pink. The difference showed in a lamp-lit photo on 12 December that looked magenta everywhere.

## How it was fitted

- **Reference:** the neutral patches of a small grey card (white and light grey), photographed under a lamp on 10 December (phone DNG).
- **Method:** the card was rendered through the app's M9 renderer with the light reading alone (no warmth), then with each half of the old ratio. The new ratio was solved so that the card's greys gain a* +4.4, b* +10 over the reading.
- **Result on the card:** the old ratio added (+6.0, +7.9), hue 53°. The new one adds (+4.6, +9.8) on the white patch and (+4.8, +9.9) on light grey, hue 64–65°.

## Checked on a second DNG (not used in the fit)

12 December, 20:46, single lamp. The app's light reading matched a white measured by hand in the same room within 0.5%, so the reading is right. The added cast is measured as the change from the reading alone:

| Surface | 4.31 | 4.32 |
|---|---|---|
| Grey carpet, a* / b* (hue) | +6.3 / +9.0 (55°) | +4.2 / +11.3 (69°) |
| Walls, added cast | hue 53° | hue 68° |
| Skin (cheeks), hue | 49° | 54° |

The real M9 tungsten grey: a* +4.4, b* +10, hue 66°.

## Known trade-off: mixed light

With a second, cooler light in the room (a TV or a window), the reading is pulled cooler and lamp-lit whites already come out yellow. The new warmth adds more yellow and less red, so they come out a little more yellow:

| 12 December 20:08, lamp and TV | 4.31 | 4.32 |
|---|---|---|
| Window sill, b* | +14.8 | +17.1 |
| White sheet, hue | 95° | 103° |

Preferring the lamp in mixed light was tried and rejected. In that frame the warmer near-grey areas are skin, a gold cushion and pine furniture, not lamp-lit whites, so picking them would turn skin pale. On six single-lamp DNGs the reading already sits on the lamp.

## Not changed

The light reading, the warmth fade with colour temperature, the brightness guard, the self-check against the phone's white, daylight photos, M10-R and Monochrom. The live view uses the same ratios. The golden render does not use lamp white, so its pins are unchanged.

## Regression coverage

`M9LampWarmth432Test` checks the new ratios and revision, that the warmth now cuts blue more than it adds red at about the old strength, and that full weight applies the new ratio to the reading. `M9LampWhite419Test` and `M9SceneWhite426Test` pass unchanged.
