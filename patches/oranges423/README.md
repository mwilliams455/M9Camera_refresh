# M9 oranges test (4.23)

An optional switch in the M9 image settings, **M9 oranges (test)**, off by default. With it off, M9 colour photos and the live view are computed exactly as in 4.22.

With it on, saturated oranges are turned slightly towards yellow. The adjustment runs at the very end of the M9 colour renderer, after the tungsten guard and golden browns, in its encoded 8-bit BT.601 domain:

- The shared chroma of each pixel pair is rotated towards yellow by up to 7° in the Cb/Cr plane. Luma is never changed, and the chroma radius is kept.
- The rotation is weighted by two smooth windows (smoothstep):
  - Cb/Cr angle (atan2(Cr, Cb)): ramps up from 115° to 125°, full to 138°, gone by 152°.
  - Chroma radius: none at 55 codes or less, full from 72.
- There is no lightness window.
- The native renderer, the live view shader and the per-pixel diagnostic trace use the same arithmetic. Monochrom and M10-R are unchanged.

A photo keeps the switch position it had when the RAW was queued, like the other M9 look settings. Each photo's sidecar records it as `m9Oranges423`, with `m9OrangesRevision`. The live view follows the setting immediately.

## Why

Every chart colour was compared with both real M9 ColorChecker JPEGs at the recommended settings (sensor colour and golden browns on, tungsten guard off, Standard contrast, Medium high saturation): ePhotozine under tungsten and LeicaRumors 2012 in daylight. Only orange and orange-yellow are off in the same direction on both, by about the same amount in the encoded Cb/Cr plane (orange −8.1° and −7.0°, orange-yellow −4.2° and −4.5°). Every other colour either disagrees between the two charts or is off by only a little.

The same app processing reproduces real M9 camera JPEGs from their own M9 DNGs to a median ΔE of 0.23–0.33 on five well-exposed pairs, oranges included. So the orange error comes from imitating the M9 sensor on a phone, not from the M9 processing.

## What the test showed, and what it can't show

Rendered through this build's code on both charts, at the settings above:

| Chart | Pixels changed | Mean ΔE, 18 colours, off → on | Orange hue, off → on (real M9) | Orange ΔE off → on |
|---|---|---|---|---|
| Tungsten (ePhotozine) | 5.0% | 5.40 → 5.25 | 53.4° → 59.7° (60.2°) | 12.0 → 10.2 |
| Daylight D50 (LeicaRumors) | 2.5% | 15.27 → 14.87 | 64.2° → 70.3° (77.9°) | 22.4 → 15.2 |

- **Orange-yellow** moves 72.0° → 75.1° on the tungsten chart (real 75.3°), ΔE 7.3 → 6.4.
- **No other chart patch changed** in either render, greys, skin, reds and yellows included.
- **With the switch off,** both chart renders are byte-identical to 4.22.
- **The remaining orange error** on the tungsten chart is mostly lightness (the app's orange is about 6 L* darker) and chroma (the real patch is clipped). Neither is changed.
- **The amount** was chosen from the tungsten chart. The daylight chart asks for about twice as much, and may be a Lightroom conversion rather than the camera's own JPEG. Larger turns (9° and 10°) made the tungsten chart worse.
- **Every saturated orange in every photo changes:** wood, terracotta, autumn leaves, sunsets. On earlier test photos, 0.2–11% of pixels changed, mostly orange wood (hue 51° → 56° on a table top). Skin, reds and a red car were unchanged.
- **Not tested on a phone** yet, and not against a real M9 photo of the same scene.
- **DNG colour profiles are unchanged.**

## Regression coverage

`M9Oranges423Test` (7 tests) checks that:

- the switch is off by default and when its setting can't be read;
- with it off, every pixel pair passes through exactly;
- the app's chart orange values are turned by the full 7°, with their chroma radius kept;
- the chart orange-yellow is turned only partly;
- skin, browns, reds, yellows, greens, blues, purples, magentas and greys are unchanged;
- the radius is kept and the turn stays between 0° and 7°;
- a one-code input step never moves the output by more than 2 codes.

`M9GoldenBrowns418Test` (7) passes unchanged. The golden renders run with the switch off and must stay pixel-identical to 4.22.
