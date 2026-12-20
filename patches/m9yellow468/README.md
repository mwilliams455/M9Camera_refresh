# M9Cam 4.68 · M9 yellow fix comparison

Based on 4.67. The package is unchanged and the version code is 27481. This stage changes nothing unless **Compare yellow fix** is turned on. That switch is in the M9 settings, below Lamp warmth, and is off by default.

When it is on, every M9 shot that saves a JPEG saves two JPEGs from the same RAW exposure:

| File suffix | Colour |
|---|---|
| A_Current | Unchanged: the same as with the switch off |
| B_YellowFix | With the yellow fix below |

The preview, the DNG and the other renderers stay as they are. While this switch is on, the 4.67 lamp warmth comparison is skipped, so each photo makes one comparison. The single Lamp warmth choice still applies to both JPEGs. RAW-only saves produce no comparison.

## What the fix changes

The shipped M9 colour correction (`M9DataSheetColour416.CORRECTION`) was fitted to the 11 unclipped patches of one real M9 tungsten chart. Every yellow and orange patch on that chart is clipped, so they were left out of the fit. The correction's blue row draws on red and green, and that drains saturated yellow. Both real M9 charts render yellow 12 to 24 chroma units stronger than the app (tungsten from ePhotozine, daylight from LeicaRumors 2012). The tungsten figure is a lower bound. See docs/notes/M9_SENSOR_KAF18500_NOTES.md.

The fix has two parts. The photo's render white blends between them.

- **Under lamps** the correction is refitted to the same tungsten chart. The clipped yellows and oranges count as lower bounds, and both skin patches are protected. It replaces the shipped correction.
- **In daylight** the shipped correction stays, because no 3×3 correction tried kept light skin as close as it does. Instead, a lift raises only strongly saturated yellows in the final encoded Cb/Cr plane, after golden browns and oranges. It applies a gain of up to 25% and turns them up to 9° further towards yellow. Its window is Cb/Cr angle 135–185° and chroma radius from 35 up. Skin, browns, reds and faint colours lie outside the window and are untouched. The gain never pushes a pixel of the pair out of 0–255.

The blend uses the render white, which keeps some of a lamp's warmth:

- At 3400 K and below, the lamp correction applies in full.
- At 4400 K and above, the shipped correction applies with the full lift.
- In between, the blend is linear in mired.

For reference, the real tungsten chart renders at 3346 K. The user's lamp-lit photos render at 3100–3900 K. The real daylight chart renders at 4707 K (D50) and 6058 K (D65), and a midday photo rendered at 5426 K. Both corrections keep white white at every temperature.

## Check on the 4.68 code

The two real charts were simulated on an idealised phone and rendered through this stage's renderer at Standard saturation and contrast, fix off and on. The figures are ΔE against the real M9 JPEG. On the tungsten chart, 7 patches are clipped, so those real values are lower bounds.

| | Tungsten off → on | D50 off → on | D65 off → on |
|---|---|---|---|
| Dark skin | 6.0 → 4.3 | 5.1 → 5.1 | 3.5 → 3.5 |
| Light skin | 9.3 → 3.7 | 6.5 → 6.5 | 5.9 → 5.9 |
| Orange | 19.4 → 10.4 | 7.6 → 5.2 | 8.6 → 5.8 |
| Orange yellow | 19.5 → 6.4 | 17.1 → 1.2 | 16.8 → 3.4 |
| Yellow | 23.9 → 5.3 | 14.8 → 6.2 | 13.1 → 6.9 |
| Median of 18 colours | 8.61 → 4.46 (11 unclipped) | 7.63 → 6.39 | 7.13 → 6.40 |

Under tungsten, 15 of 18 colour patches improve. Two get worse: blue flower (2.5 → 4.5) and purplish blue (2.7 → 4.0). The darker greys shift by up to 1.9. In daylight no patch gets worse. A sweep from 3000 K to 6500 K with perfect white balance changes smoothly, and skin is identical from 4400 K up.

An earlier ramp from 2856 K to 5000 K mixed 8% of the lamp correction into the D50 chart and made light skin worse there (6.5 → 7.3). That is why the ramp now ends at 4400 K.

## Limits

- The evidence is two published chart JPEGs whose camera settings are unknown.
- The phone was idealised in the simulation, not measured.
- Daylight skin is unchanged, not improved. Dark skin keeps its red lean outdoors.
- The lift and the lamp correction have not yet been seen in phone photos. That is what the comparison is for.

## Sidecar

The usual photo's sidecar has two new entries:

- `renderer.m9YellowTest468`: the render white `cct`, `lampWeight`, `liftStrength` and the `correction` used. With the fix off, `on` is false.
- `renderer.m9YellowCompare468`: written when the comparison ran. It holds both file names, B's colour block, whether B saved, and its render time.

The live view is unchanged. The fix is in native C++, which renders the photo, and in the Java trace path. Both use the same arithmetic: a host check agreed to 1e-13 on 197,136 chroma pairs.
