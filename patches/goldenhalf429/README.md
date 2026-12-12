# M9 golden browns at half strength (4.29)

The **golden browns** turn in M9 colour mode is halved, from 14° to 7° in the Cb/Cr plane, in the photo (native), the Java fallback and the live view shader. Its colour, chroma and brightness windows are unchanged, and it stays always on (4.28). Nothing else changes; Monochrom and M10-R are unchanged.

## Why

Golden browns only turns dark pixels: full strength up to a pixel-pair luma of 90, fading out by 125. On a face lit from one side that splits the face in two: the shadowed side is turned golden and the lit side is not.

On a phone DNG of an indoor portrait under lamps (08:13, 12 December), rendered through the app, skin hue by L* band:

| L* | 20 | 30 | 40 | 50 | 60 | 70 | 80 |
|---|---|---|---|---|---|---|---|
| 4.28 (14°) | 52° | 50° | 39° | 32° | 31° | 36° | 49° |
| Off | 36° | 33° | 31° | 32° | 31° | 36° | 49° |
| **4.29 (7°)** | **44°** | **41°** | **35°** | 32° | 31° | 36° | 49° |

The shadow-to-lit step goes from about 21° to about 13°. Lit skin does not change.

Both real M9 ColorChecker charts, rendered through the app at the recommended settings (Standard contrast, Medium high saturation, tungsten guard off), each with its white matched to the real chart's greys:

| | Tungsten (ePhotozine) | Daylight D50 (LeicaRumors) |
|---|---|---|
| Dark skin, real M9 | 54° | 65° |
| Dark skin, 4.28 (14°) | 59° (ΔE 4.7) | 65° |
| Dark skin, golden browns off | 42° (ΔE 7.4) | 46° |
| **Dark skin, 4.29 (7°)** | **51° (ΔE 4.1)** | **56°** |
| Light skin (all three) | 43° (real 39°) | 52° (real 36°) |
| Mean ΔE over 18 colours, before → after this stage | 4.28 → 4.23 | 15.25 → 15.24 |

Half strength is closer to the real M9 on the tungsten chart and further on the daylight chart, so the two charts disagree on the amount; the overall match is unchanged on both. It is chosen because it halves the two-toned face while keeping most of the dark-skin turn both charts ask for.

## Not changed, and why

- **Lit skin still leans pink** (about 31° on that face). M9 sensor colour (4.16) causes most of it, turning skin about 9° towards red. Both real M9 charts render light skin pinker than the app does (39° and 36°, against the app's 43° and 52°), so pink lit skin is consistent with the M9 and is left alone.
- **Turning every brightness the same way** was tested and rejected: it would end the two-toned face, but would move the charts' light skin far from the real M9 (tungsten 54°, ΔE 10.4; daylight 74°).
- **Keying the turn on skin colour instead of brightness** was rejected: in that portrait the shadowed side is as saturated as the chart's dark skin (warm bounce light), so it would still be turned.

## Golden render

The look changes on purpose, so the M9 colour pins in `scripts/ci/golden/expected.json` are re-pinned from this stage:

- **All 23 M9 colour cases changed**, as expected. Only dark brown pixels move: 0 to 10.5% of each image, by up to 8 code values (ΔE up to 6.3 on the chart preview). Greys are unchanged.
- **All 7 Monochrom cases are identical**; output sizes are unchanged.
- **The other golden checks pass**: 50 MP against 12.5 MP (M9 0.266 code values, Monochrom 0.032), the 50 MP patch check at 4096x3072, the dark room renders and the ISO push.
- **M10-R** does not use this class; its golden render runs in CI.

## Limits

- **One portrait and two charts.** The amount is a compromise between charts that disagree; it has not been checked against a real M9 photo of a face.
- **Faces are still somewhat two-toned** in strong side light, about 13° from shadow to lit on that portrait.
- **DNG colour profiles are unchanged.**
