# M9 fixed look (4.28)

**M9 sensor colour** (4.16), **golden browns** (4.18) and **M9 oranges** (4.23) are now always on in M9 colour mode, and their switches are gone from both settings screens. Photos and the live view both use them. Monochrom and M10-R are unchanged.

What stays a setting: saturation, contrast, sharpness, lens falloff, the tungsten guard and the M9 Kelvin table.

## Why

These were the settings in daily use, and each one moves the app towards real M9 photos:

| Setting | Evidence |
|---|---|
| Sensor colour | Fitted to the real M9 tungsten chart (median ΔE 8.8 → 4.5). Also checked on the real M9 daylight chart, which it was not fitted to (below). |
| Golden browns | Both real M9 charts render dark skin more golden than the app; it brings dark skin within a few degrees on both. No other patch moves by 0.5 ΔE or more. |
| Oranges | Both real M9 charts render saturated orange more yellow than the app; it brings the tungsten chart's orange from 53° to 60° (real 60°). No other patch changes. |

### Sensor colour in daylight

Up to now sensor colour had only been checked under tungsten, the light it was fitted to. Rendered through the app at the recommended settings (Standard contrast, Medium high saturation, golden browns and oranges on, tungsten guard off), both real M9 charts, with each render's white matched to the real chart's greys:

| Chart | Mean ΔE, 18 colours, sensor colour off → on | Patches better by more than 1 ΔE | Worse by more than 1 ΔE |
|---|---|---|---|
| Tungsten (ePhotozine; fitted) | 8.9 → 4.3 | 7 | 3 (foliage, bluish green, purple) |
| Daylight D50 (LeicaRumors; not fitted) | 20.2 → 15.4 | 13 | 2 (orange yellow, cyan) |

The daylight chart is much further from the app overall, and may be a Lightroom conversion rather than the camera's own JPEG, so its absolute numbers mean less than the direction: sensor colour moves both charts towards the real M9.

## Golden render

The look changes on purpose, so the M9 colour pins in `scripts/ci/golden/expected.json` are re-pinned from this stage:

- **All 23 M9 colour cases changed**, as expected. On the golden chart, greys are unchanged (ΔE 0 to 1.1) and colours move by ΔE 1.6 to 18.8, mostly towards lower chroma, as sensor colour does.
- **All 7 Monochrom cases are identical**; output sizes are unchanged.
- **The other golden checks pass**: 50 MP against 12.5 MP (M9 0.266 code values, Monochrom 0.032), the 50 MP patch check at 4096x3072, the dark room renders, the ISO push, repeatability, the one-bit flip and the plan intent.
- **M10-R** does not use these classes; its golden render runs in CI.

## Limits

- **No real M9 photo of the same scene** has been compared; the evidence is two charts.
- **Oranges** takes its amount from the tungsten chart; the daylight chart asks for about twice as much.
- **Sensor colour** is fitted to one review camera whose settings are unknown, and the phone's own colour error adds to whatever remains.
- **DNG colour profiles are unchanged**: they still use the M9 DNG matrices, so a RAW editor shows the plain M9 colour.
- **There is no way to turn them off** in the app any more. The renderer still takes each as a flag, so a later version can bring a switch back.
