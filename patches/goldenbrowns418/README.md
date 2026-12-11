# M9 golden browns test (4.18)

An optional switch in the M9 image settings, **Golden browns (test)**, off by default. With it off, M9 colour photos and the live view are computed exactly as in 4.17.

With it on, dark, moderately coloured skin and brown tones are turned towards golden brown. The adjustment runs at the very end of the M9 colour renderer, after the tungsten guard, in its encoded 8-bit BT.601 domain:

- The shared chroma of each pixel pair is rotated towards yellow by up to 14° in the Cb/Cr plane. Luma is never changed, and the chroma radius is kept.
- The rotation is weighted by smooth windows:
  - Cb/Cr angle (atan2(Cr, Cb)): ramps up from 90° to 105°, full to 135°, gone by 155°.
  - Chroma radius: none below 16 codes (greys and faint casts), full from 24 to 38, gone by 55 (reds, oranges).
  - Pair mean luma: full up to 90, gone by 125 (light skin).
- The native renderer, the live view shader and the per-pixel diagnostic trace use the same arithmetic. Monochrom and M10-R are unchanged.

A photo keeps the switch position it had when the RAW was queued, like the other M9 look settings. Each photo's sidecar records it as `m9GoldenBrowns418`. The live view follows the setting immediately.

## Why

Two real M9 ColorChecker JPEGs from different sources (ePhotozine under tungsten, LeicaRumors 2012 in daylight) both render the dark skin patch more golden than this renderer does, by 12–22°. They disagree on most other colours, so only this one difference is adjusted. Details are in `docs/notes/M9_SENSOR_KAF18500_NOTES.md`.

## What the test showed, and what it can't show

Rendered through this build's code with the M9 sensor colour switch on and Medium high saturation, each render's white matched to the real chart's greys:

| Chart and settings | Dark skin hue, switch off → on (real M9) | Dark skin ΔE76 off → on |
|---|---|---|
| Tungsten, Medium high contrast, guard on | 34° → 52° (54°) | 12.0 → 6.3 |
| Tungsten, Medium high contrast, guard off | 41° → 57° (54°) | 9.1 → 6.4 |
| Tungsten, Standard contrast, guard off | 42° → 59° (54°) | 7.4 → 4.9 |
| Daylight D50, Medium high contrast | 43° → 64° (65°) | 15.1 → 13.4 |
| Daylight D50, Standard contrast | 46° → 66° (65°) | 14.8 → 14.1 |
| Daylight D65, Medium high contrast | 43° → 63° (65°) | 13.0 → 11.6 |

- **No other chart patch moved by 0.5 ΔE or more**, greys included, in any of the six renders.
- **Fitted to two photos:** the amount was chosen to fit both charts, which disagree by about 11° on the real dark skin hue. The LeicaRumors image may be a Lightroom conversion rather than the camera's own JPEG.
- **Other browns change too:** wood, hair, fur and tan objects in the same range of darkness and colour are turned the same way. Whether a real M9 does that is not tested.
- **Lightness-dependent:** skin in shadow is turned and skin in bright light isn't, with a smooth change between luma 90 and 125. On faces with strong side light this can show as a slightly more golden shadow side.
- **The phone's own colour error isn't corrected.**
- **DNG colour profiles are unchanged.**

## Regression coverage

`M9GoldenBrowns418Test` checks that:

- the switch is off by default and when its setting can't be read;
- with it off, every pixel pair passes through exactly;
- the app's dark skin chart value is turned by the full 14°, with its chroma radius kept;
- greys, faint casts, greens, blues, purples and magentas are unchanged;
- light skin, reds, oranges and orange-yellow from the chart renders are unchanged;
- luma is never changed and the turn stays between 0° and 14°;
- a one-code input step never moves the output by more than 2.5 codes.

The golden renders run with the switch off and must stay pixel-identical to 4.17.
