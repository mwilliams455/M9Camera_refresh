# M9 sensor: Kodak KAF-18500 colour response

Notes on the Leica M9's image sensor and its published colour response, and what a test
with that response showed about the app's M9 colour. Written 2026-12-10, after stage 4.14.

## The sensor

- **Kodak KAF-18500**, now made by onsemi: a full-frame colour CCD, 5270 x 3516 photoactive
  pixels, 6.8 µm square pixels, pigmented RGB Bayer filters with microlenses. The M9's DNGs are
  5212 x 3472, a crop of that area.
- **Colour variant:** the data sheet lists one colour part, "Special Color", with a sealed
  IR-absorbing cover glass: Schott **S8612**, 0.8 mm, AR coated. The infrared cut is in
  the sensor's own cover glass, not in a separate filter.
- **Peak quantum efficiency** (data sheet Table 8): red 30%, green 45%, blue 40%.
- **Source:** onsemi data sheet KAF-18500/D, Rev. 2, April 2015 (Semiconductor Components
  Industries). The copy used was downloaded from Digi-Key
  (`mm.digikey.com/.../KAF-18500_Rev2_Apr2015.pdf`), sha256
  `e5dcd2157d8ecfb784e766c4dd53e2c956dea3cb6ae56f21b894bc17d983a4b3`. The PDF itself is not
  in the repo.

## The curves

Figure 6 of the data sheet, "KAF-18500 Quantum Efficiency with S8612 (IR-cut) with MAR coating
@ 0.8 mm thickness", is a vector graph. The values below were read from its drawing data, not
traced by eye. The three peaks match the data sheet's stated 30/45/40%. They are **typical**
values, not measurements of any particular camera, and they include the cover glass but not
the lens.

What stands out:

- **Red is narrow and short.** It peaks at 590 nm and is above half its peak only from about
  580 to 620 nm. It rises steeply from 570 to 590 nm, and the S8612 glass cuts deep red: from
  660 nm it is below 0.04, about an eighth of its peak.
- **Red has a second, violet response:** about 0.06-0.07 between 380 and 400 nm, roughly a
  fifth of its peak. Under tungsten light this is only about 1.5% of the red signal from a
  white surface, so it matters mainly for violet and purple objects.
- **Green** peaks at 530 nm, above half its peak from about 500 to 580 nm, and still has
  0.19-0.26 at 580-590 nm, where red is rising.
- **Blue** peaks at 480 nm, above half its peak from about 410 to 520 nm.
- **The two green pixel types** (Figure 7) differ by at most about 0.018 in absolute QE.

Absolute QE, 10 nm steps:

| nm | R | G | B |
|---:|---:|---:|---:|
| 350 | 0.026 | 0.017 | 0.017 |
| 360 | 0.036 | 0.020 | 0.010 |
| 370 | 0.050 | 0.018 | 0.014 |
| 380 | 0.061 | 0.026 | 0.033 |
| 390 | 0.068 | 0.029 | 0.101 |
| 400 | 0.061 | 0.036 | 0.187 |
| 410 | 0.045 | 0.039 | 0.236 |
| 420 | 0.033 | 0.041 | 0.257 |
| 430 | 0.025 | 0.050 | 0.292 |
| 440 | 0.020 | 0.061 | 0.321 |
| 450 | 0.015 | 0.074 | 0.346 |
| 460 | 0.015 | 0.101 | 0.365 |
| 470 | 0.018 | 0.155 | 0.396 |
| 480 | 0.021 | 0.200 | 0.405 |
| 490 | 0.021 | 0.219 | 0.381 |
| 500 | 0.025 | 0.272 | 0.340 |
| 510 | 0.033 | 0.351 | 0.292 |
| 520 | 0.048 | 0.421 | 0.225 |
| 530 | 0.058 | 0.450 | 0.160 |
| 540 | 0.047 | 0.434 | 0.111 |
| 550 | 0.041 | 0.408 | 0.071 |
| 560 | 0.042 | 0.372 | 0.050 |
| 570 | 0.060 | 0.318 | 0.039 |
| 580 | 0.209 | 0.262 | 0.036 |
| 590 | 0.298 | 0.193 | 0.031 |
| 600 | 0.268 | 0.119 | 0.023 |
| 610 | 0.212 | 0.061 | 0.017 |
| 620 | 0.158 | 0.033 | 0.010 |
| 630 | 0.123 | 0.023 | 0.009 |
| 640 | 0.087 | 0.015 | 0.007 |
| 650 | 0.061 | 0.010 | 0.005 |
| 660 | 0.039 | 0.007 | 0.005 |
| 670 | 0.026 | 0.005 | 0.004 |
| 680 | 0.015 | 0.005 | 0.002 |
| 690 | 0.010 | 0.004 | 0.002 |
| 700 | 0.007 | 0.002 | 0.002 |
| 710 | 0.004 | 0.002 | 0.001 |
| 720 | 0.002 | 0.002 | 0.001 |
| 730 | 0.002 | 0.001 | 0.001 |
| 740 | 0.001 | 0.001 | 0.001 |
| 750 | 0.001 | 0.001 | 0.001 |
| 760 | 0.001 | 0.001 | 0.001 |
| 770 | 0.001 | 0.001 | 0.001 |
| 780 | 0.001 | 0.001 | 0.001 |
| 790 | 0.001 | 0.001 | 0.001 |
| 800 | 0.001 | 0.001 | 0.001 |

## Test: does the published response explain the app's M9 colour difference?

**Not at the M9's Standard saturation setting.** This was a pass-or-fail test, and it failed at
Standard. See the follow-up below: the result depends on the review camera's unknown saturation
setting.

Background: in the earlier chart test, the app's M9 colours under tungsten came out about ΔE 8
from a real M9's ColorChecker JPEG, from the ePhotozine Leica M9 review. That held even with a
perfectly accurate phone. Most colours came out weaker than the real M9's. The app models the M9
sensor with one 3x3 matrix, the ColorMatrix pair from the M9's DNGs. The question was whether
the real sensor's response, from its data sheet, would account for the gap.

Method:

1. Simulate the 24-patch ColorChecker (BabelColor average spectra) under CIE illuminant A, using
   the data-sheet curves as the M9 sensor.
2. Feed the result to the app's M9 processing, the part that reproduces real M9 JPEGs from real
   M9 DNGs, with the tungsten guard off and standard saturation.
3. Fit white balance, exposure and flare so the greys match the real M9 chart, then compare the
   18 colour patches.
4. Do the same with the single-matrix sensor model the app uses now, on the same grid.

| Sensor model under tungsten | Median ΔE vs real M9 | Saturation vs real M9 (median) |
|---|---|---|
| Single M9 matrix (app today) | 8.0 | 92% |
| Data-sheet curves | 10.4 | 85% |

With the data-sheet curves the app's M9 colours move **further** from the real M9 chart, and
less saturated. This is a property of the curves themselves: read back through the M9 matrix,
the data-sheet sensor records the chart 4-30% less saturated than the matrix model assumes. The
largest differences are yellow, yellow-green and green. The best possible single matrix for the
data-sheet sensor would be about ΔE 3 from exact under tungsten (median), so the single-matrix
simplification is not the main source of the gap either.

The fluorescent chart from the same review could not be used: the lamp type is unknown, and in
this run the greys did not fit (grey ΔE about 13, with the fit at the edge of its range).

## Follow-up: the review camera's saturation setting

The review JPEGs carry no metadata, so the camera's saturation setting is unknown. The app has
the M9's own five saturation levels (firmware matrices M00-M09), so the same test was repeated
at the two levels above Standard:

| Saturation level | Single M9 matrix (app today) | Data-sheet curves |
|---|---|---|
| Standard | ΔE 8.0, saturation 92% | ΔE 10.4, saturation 85% |
| Medium high | ΔE 6.6, 106% | **ΔE 5.7, 96%** |
| High | ΔE 9.1, 116% | ΔE 6.9, 107% |

(Median ΔE over the 18 colour patches. Saturation is the median app/real chroma ratio.
Medium high and High used a smaller white/exposure/flare grid around the Standard fit; the
grey match was ΔE 1.4-1.7 in every case.)

The closest match found is the **data-sheet curves at Medium high**: saturation within 4% of
the real chart. The remaining differences are mostly in blues and cyans, which come out too
strong (blue sky and blue flower about 1.3x) and with hue shifted by up to 16 degrees. That is
still a visible difference, short of a close match (about ΔE 3). So it fits the idea that the
review camera was set to Medium high saturation, but doesn't prove it. If the reviewer used
Standard, the data-sheet curves fit worse than today's matrix; if Medium high, better.

## Follow-up: the review camera's contrast setting

Contrast is unknown too. The M9's five contrast levels are firmware tone curves (curve00-04).
Every contrast level was combined with Standard, Medium high and High saturation, for both
sensor models. Contrast and lens flare both change how light and dark the patches come out, so
the flare range was widened (0 to 0.08 of white) until the fit no longer hit its limit, except
at High contrast, where it stopped at 0.08.

Best median ΔE at each contrast level (the saturation level that gave it in brackets), and how
well the four grey steps matched:

| Contrast | Data-sheet curves | Single M9 matrix (app today) | Grey steps (ΔE) |
|---|---|---|---|
| Low | 6.8 (High) | 8.3 (Standard) | 2.5-2.8 |
| Medium low | 5.8 (Medium high) | 7.4 (Medium high) | 1.7-2.1 |
| Standard | **5.7 (Medium high)** | 6.6 (Medium high) | 1.4-1.7 |
| Medium high | 6.0 (Medium high) | 7.4 (Medium high) | 1.4-1.9 |
| High | 6.0 (Medium high) | 8.2 (Medium high) | 2.3-2.5 |

No contrast level matches better than Standard. Standard and Medium high also reproduce the
chart's grey steps best. So contrast does not account for the remaining difference. The closest
match stays the data-sheet curves at Standard contrast and Medium high saturation, about ΔE 5.7.

## Follow-up: a colour correction fitted to the real chart

The last test added a correction on top of the data-sheet curves, at Standard contrast. It is a
3x3 matrix on the white-balanced M9 sensor values, with rows summing to 1 so whites and greys
are unchanged. It was fitted to the real M9 tungsten chart through the app's M9 processing, in
two linearised rounds, each rendered.

- **Patches used:** only the 11 colour patches that are not clipped in the review JPEG. Clipped
  patches (orange, yellow green, orange yellow, blue, red, yellow, cyan) can't be trusted as
  targets.
- **Overfitting check:** each patch was also scored with a correction fitted without it
  (leave-one-out), so the "held out" figures measure the correction on colours it never saw.

| Saturation level | No correction | With correction, held out | Correction matrix |
|---|---|---|---|
| Medium high | ΔE 5.8 | **ΔE 4.7** (round 1) | rows [1.046 -0.092 0.046], [-0.018 1.036 -0.019], [0.016 0.051 0.933] |
| Standard | ΔE 9.5 | ΔE 5.1 (round 2) | rows [1.253 -0.222 -0.030], [-0.053 1.109 -0.056], [-0.017 0.011 1.006] |

(Median ΔE over the 11 unclipped colour patches. At Medium high, the second round came out
slightly worse when rendered, ΔE 5.5 held out, so round 1 is shown. The grey steps stayed
within ΔE 1.1-3.6 throughout.)

- **Held-out errors are close to the fitted ones,** so the correction isn't simply memorising
  the patches.
- **It doesn't reach a close match** (about ΔE 3).
- **At Standard saturation the correction has to be large:** about 25% more red relative to
  green. It does much the same job as the Medium high saturation setting.
- **What a 3x3 can't fix:** foliage and purple stay about 15-25% too weak, dark skin and magenta
  stay off by ΔE 5-8, and blue flower comes out up to 1.3x too strong.
- **The only lever left is a per-hue adjustment.** With one photo and 11 usable patches, that
  would mostly reproduce this one photo, so it was not tried.

## What this leaves

- The app's M9 processing reproduces real M9 JPEGs from real M9 DNGs (ΔE 0.44 on 11 pairs).
  The real M9 chart JPEG is more saturated than either sensor model produces. So the difference
  most likely lies outside the sensor model. That rests on one review image and is unverified.
- Remaining explanations, none confirmed:
  - the review camera's settings (its chart JPEGs carry no metadata). Medium high saturation
    with Standard contrast fits best of all 25 combinations, but leaves about ΔE 5.7;
  - the actual chart against the BabelColor average spectra;
  - the review's lamp against illuminant A.
- The data-sheet curves are typical values. A particular M9 may differ.
- Nothing in the app was changed because of this test.

## Tungsten guard on top of the 4.16 switch (11 December 2026)

The 4.16 correction was fitted with the tungsten guard off. This test adds the guard on the same
simulated tungsten chart, rendered through the M9 code shipped in 4.17 (identical to 4.16),
with the data-sheet sensor and correction on and Medium high saturation. The guard ran at weight
0.996: the scene white read 3250 K. An idealised phone was assumed, as in the earlier tests.
The switch-on, Standard contrast, guard-off render was byte-identical to the 4.16 result.

Median ΔE76 over the 11 unclipped colour patches, against the real M9 tungsten chart:

| Contrast | White | Guard off | Guard on |
|---|---|---|---|
| Standard | fixed (4.16 fit) | 5.00 | 6.30 |
| Standard | re-matched to the greys for each case | 4.48 | 5.94 |
| Medium high | fixed (4.16 fit) | 6.85 | 7.70 |
| Medium high | re-matched to the greys for each case | 7.61 | 6.68 (all 18 patches: 6.16 off, 6.92 on; ΔE00 4.17 off, 4.04 on) |

What the guard changes, whichever white is used:

- skin hue turns 8-9° towards red (dark skin, light skin, orange, orange yellow);
- yellows, greens and yellow green lose 13-20% chroma, foliage 22%, bluish green 14%;
- blues, purples and magenta are unchanged.

Against the real chart:

- At Standard contrast, the setting the correction was fitted at, the guard takes the colours
  further from the real M9.
- At Medium high contrast it is roughly even overall. Medium high contrast adds about 8% chroma,
  and the guard takes that back in skin and reds, while yellows, greens and foliage, already too
  weak, lose more.
- Dark skin is too red with the guard off (hue 38-42° against the real M9's 54°), and the guard
  turns it further (31-34°).
- Light skin hue depends on the white match by about 5-9°: guard off 40-46°, guard on 31-38°,
  real M9 39°.

Limits: one review image of unknown settings; idealised phone, so this doesn't show whether the
phone itself still needs the guard under warm light; in the user's room the phone reads about
3250-3700 K, where the guard runs at roughly 0.6-1.0. Nothing in the app was changed because of
this test.

**28 December 2026:** the phone does not need it. With the lens's own colour error corrected (5.21,
5.22) the guard undoes most of the correction in lamp light, and a real M9's lamp-lit RAW through the
app's M9 steps matches its JPEG to 1.1 without the guard and to 3.6 with it. From 5.23 the guard is off
by default (`patches/m9truedefault523/README.md`), and from 5.24 it is gone (`patches/m9noguard524/README.md`).

## Second real M9 chart: LeicaRumors, April 2012

Source: "Quick Leica M9 vs. Fuji X-Pro1 image comparison" (leicarumors.com, 11 April 2012), the
image labelled "Leica M9" in its Colors section, `Leica-M9-f2.8-color-test.jpg`
(sha256 e9a29579…e1f6e, 1200x799). The article gives ISO 200, f/2.8, 1/30 s. The file has no
metadata, so the light, the JPEG settings and whether it is an in-camera JPEG or a Lightroom
conversion are unknown. No patch is clipped. The chart stands rotated by 90°.

Method: the BabelColor average ColorChecker simulated under D50 and D65 through the M9 code
shipped in 4.17, with the white, exposure and flare fitted to the real greys (grey ΔE76 1.0-1.2
at Standard contrast).

| App setting | Median ΔE76 (18 colours) | ΔE00 | App chroma / real |
|---|---|---|---|
| Switch off, Standard saturation | 9.7-10.3 | 5.1-5.5 | 1.16-1.19 |
| Switch off, Medium high | 14.5-15.9 | 6.3 | 1.33-1.38 |
| Switch on, Medium high | 11.8-12.5 | 6.1-6.8 | 1.19-1.22 |

Agreement with the ePhotozine tungsten chart:

- **Dark skin agrees.** Both real M9 photos render dark skin more golden than the app: here hue
  65° against the true chart colour's 46°; the app is 7-8° redder with the switch off and 19°
  redder with it on. On the ePhotozine chart the switch-on app was 12-14° redder.
- **Foliage does not.** Here the real M9 foliage is richer than the true colour (C* 34.6 against
  25.5), as on the ePhotozine chart, but the app under daylight is as rich or richer (ratio
  1.14-1.19).
- **Overall saturation is the opposite.** This photo is slightly less saturated than the true
  chart colours (median 0.94) and the app is 16-22% stronger than it; the ePhotozine chart was
  stronger than the app. Light skin here is very pale (C* 12 against 25).
- This photo also turns warm colours 15-20° towards yellow (orange 78° against 58°, orange
  yellow 94° against 74°) and blues towards purple. That suggests different processing from the
  ePhotozine photo, possibly a Lightroom conversion; it cannot be checked.

Only the dark skin difference is seen in both independent photos. Nothing in the app was changed.

## Golden browns test switch (4.18, 11 December 2026)

The one difference both real M9 charts share, dark skin rendered more golden, is now an optional
switch, **Golden browns (test)**, off by default. It turns the shared chroma of each pixel pair
towards yellow by up to 14° in the encoded BT.601 Cb/Cr plane, only for dark (pair luma up to
90, gone by 125), moderately coloured (chroma radius 24-38, none below 16 or from 55)
skin and brown hues (Cb/Cr angle 105-135°, gone below 90° and from 155°). Luma is unchanged.
See `patches/goldenbrowns418/README.md`.

Rendered through the 4.18 code with the sensor colour switch on and Medium high saturation:

| Chart and settings | Dark skin hue off → on (real M9) | Dark skin ΔE76 off → on |
|---|---|---|
| ePhotozine tungsten, Medium high contrast, guard on | 34° → 52° (54°) | 12.0 → 6.3 |
| ePhotozine tungsten, Medium high contrast, guard off | 41° → 57° (54°) | 9.1 → 6.4 |
| ePhotozine tungsten, Standard contrast, guard off | 42° → 59° (54°) | 7.4 → 4.9 |
| LeicaRumors D50, Medium high contrast | 43° → 64° (65°) | 15.1 → 13.4 |
| LeicaRumors D50, Standard contrast | 46° → 66° (65°) | 14.8 → 14.1 |
| LeicaRumors D65, Medium high contrast | 43° → 63° (65°) | 13.0 → 11.6 |

No other patch moved by 0.5 ΔE or more. On the LeicaRumors chart the remaining dark skin
difference is mostly chroma (the real patch is much paler, C* 16.6 against 26-29), which the
switch does not change because the two charts disagree on it.

The first design also turned the warm greys of the tungsten render (chroma radius 12-14 at
about 130°) by up to 5 ΔE, which would have shifted shadows in warm light. The chroma floor of
16 was added to leave them alone.

## Lamp white test switch (4.19, 11 December 2026)

See `patches/lampwhite419/README.md`.

Under lamps, auto white balance used the phone's reported white, which rendered the user's room
with a yellow-green cast. The only real M9 photo under lamp light, the ePhotozine tungsten
chart, kept a mild orange warmth: its mid and dark greys sit at about a* +4.4, b* +10. The
11 real M9 daylight JPEGs (auto white balance) keep whites close to neutral.

Three of the user's RAWs from one room, rendered through the 4.19 code with the sensor colour
and golden browns switches on, guard off, Standard contrast, Medium high saturation. The whites
are the room's white and grey objects, as ΔE76 from that M9 lamp-light grey:

| Photo | Estimate (phone calibration) | Weight | Phone's white | Lamp white |
|---|---|---|---|---|
| 06:38 | 3240 K | 0.997 | 4.6 | 2.5 |
| 08:17 | 3336 K | 0.970 | 10.0 | 0.9 |
| 08:22 | 3377 K | 0.949 | 11.7 | 3.5 |

- The estimate, read from the RAW alone, was within about 5% of the white objects in all three
  photos; the phone's white was 5-8% off in red and 12-28% off in blue.
- The keep ratio (R ×1.1603, B ×0.8754) was fitted on these same three photos, so they are
  where it should look best.
- Blue wall: teal-green to near grey or blue-grey. Yellows: chroma 51 against 73 (chair) and
  61 against 77 (toy). Skin: hue 50-51° against 61-62° with the phone's white; the real M9
  dark skin patch is 54°. Reds unchanged. Fur lit by a screen came out pinkish in one photo.
- Golden browns was not re-tuned: under this white skin lands 3-4° short of the real M9, on
  the chart it lands 5° past it.
- 4.32: that keep ratio was refitted on a grey card's neutral patches (R ×1.1478, B ×0.8472). The room objects it was fitted on were not neutral, so it added the warmth at hue 53° (peach-pink) instead of the M9's 66°. See `patches/lampwarmth432/README.md`.

## Lamp white fade and brightness guard (4.20, 11 December 2026)

See `patches/lampwhite420/README.md`.

The first 4.19 phone photo (10:15, mixed window and room light) read the light as 4503 K and
got none of the lamp warmth, because 4.19's fade borrowed the tungsten guard's 4500 K cut-off.
To replace that cut-off with the M9's own behaviour, the 11 real M9 DNG and JPEG pairs were
measured: the light from each RAW with the same grey search, the M9's chosen white from the
DNG's AsShotNeutral, and the leftover cast from the JPEG's near-grey surfaces.

- The M9 left about half of the difference between the light and 6250 K uncorrected:
  M9 white (mired) = 0.491 × light + 81.4 on 9 photos, residual 11 mired. Leaving one photo
  out, the slope is 0.38-0.61 and the neutral point 6070-6540 K.
- Near 5000 K the M9 still left greys warm (b* +6.5 and +0.7); in daylight near neutral
  (b* +0.6 to +4.3); in shade bluish (b* −2.4 to −15.3).
- In two photos a sunlit brick wall filled the frame. The grey search read the light as
  2980 K and 4136 K; the M9 was not fooled (4561 K and 6349 K). Those two were left out of the
  fit, and they are why 4.20 adds a scene-brightness guard: the M9 photos sit at EV 9.8-12.9,
  the user's lamp-lit room at EV 2-5.

4.20: weight = clamp(0.51 × (1e6/CCT − 160) / 50, 0, 1) × brightness guard (full at EV 8,
none at EV 10). The user's three room RAWs are essentially unchanged; the 10:15 photo would get
about 63% of the warmth (greys about a* +2.8, b* +6.3). That is warmer than the hand-made
"middle panel" preview (about b* +3.3) the user preferred; the amount now comes from the M9
data rather than a guess. Shade is left to the phone's white, and orange is not turned.


## Chart correction refitted at Standard saturation (19 December 2026)

Question: the shipped correction (H in `M9DataSheetColour416.CORRECTION`) was fitted with the app
at Medium high saturation against the ePhotozine tungsten JPEG, whose camera settings are
unknown. If that JPEG was taken at Standard, H might partly stand in for the difference between
the two saturation levels.

Method: the 4.65 M9 colour core on the Linux host (the golden-render natives), with the
data-sheet colour, Golden browns and Oranges off, the tungsten guard off, Standard contrast and
no falloff. The input is a simulated ColorChecker (BabelColor average) under CIE A as the shipped
data-sheet matrices (K_A, K_D65) record it, i.e. an idealised phone. The real chart's greys were
re-matched (white, exposure, flare) at each saturation level. The correction was fitted to the 11
unclipped colour patches by Gauss-Newton with a rendered step-size search, every step rendered,
with leave-one-out refits for the held-out scores. Control: the same fit at Medium high.

Tungsten chart (ePhotozine), median ΔE76 over the 11 unclipped colour patches:

| App saturation | Correction | Fitted | Held out | Colour strength app/real |
|---|---|---|---|---|
| Medium high | shipped H | 4.72 | – | 1.05 |
| Medium high | refitted (control) | 4.21 | 5.14 | 1.03 |
| Standard | shipped H | 7.80 | – | 0.83 |
| Standard | refitted at Standard | 4.48 | 5.13 | 1.02 |

The Standard refit's rows are [1.278 −0.288 0.009], [−0.083 1.130 −0.047], [−0.007 0.063 0.944]:
about 28% more red relative to green, as the December data-sheet-curve refit found (25%). On
this chart the two routes tie.

Independent check: the LeicaRumors daylight chart, which neither fit used, simulated under D50
and D65 with its greys re-matched (grey ΔE76 0.8-1.0). Median ΔE76 over all 18 colours:

| App saturation | Correction | D50 | D65 | Colour strength app/real |
|---|---|---|---|---|
| Standard | shipped H | 7.90 | 7.41 | 0.93-0.94 |
| Standard | none | 8.07 | 8.76 | 1.06 |
| Standard | Medium high refit | 8.57 | 8.30 | 0.93-0.95 |
| Standard | Standard refit | 11.91 | 14.57 | 1.14-1.16 |
| Medium high | shipped H | 11.59 | 11.71 | 1.14-1.15 |
| Medium high | Medium high refit | 12.98 | 13.11 | 1.16-1.17 |

- The Standard refit is the worst option on the daylight chart: skin and reds come out far too
  strong (D65: dark skin C* 22.8 against 16.6, light skin 19.0 against 12.1, moderate red 58.8
  against 43.8).
- The shipped H at Standard is the closest to the daylight chart. Medium high is about 15% more
  colourful than that photo, while it matches the tungsten chart.
- The two real charts disagree on overall colour strength: the tungsten JPEG is stronger than the
  simulation, the daylight JPEG weaker. Both have unknown settings, and the daylight one may be a
  Lightroom conversion, so neither settles which saturation level a real M9 Standard JPEG matches.
- Dark skin stays too red on both charts whichever correction is used (daylight: hue 45° against
  65°); that is what Golden browns addresses, and it was off here.

Result: no evidence that H stands in for a saturation difference that a Standard refit would
fix. The Standard refit fits the chart it was made from and fails on the independent one, so the
shipped correction stays. Nothing in the app was changed.

Limits: two published JPEGs of unknown settings; an idealised phone, so the phone's own colour
errors are not included; simulated chart spectra and illuminants.

## Weak yellows: correction H removes them (19 December 2026)

Desktop check with the same chart harness as the Standard refit, at Standard saturation and
contrast, with Golden browns and Oranges on (as shipped). Each case was re-matched to the chart's
greys (grey ΔE76 0.5-2.4).

**Golden browns and Oranges, on or off.** Each changes only its own patches, and on both charts
each brings those patches closer to the real M9 (dark skin ΔE 5.8/5.6/4.7 on against 8.0/7.5/6.3
off under tungsten/D50/D65; orange 16.4/11.8/13.1 against 16.8/15.7/17.4). Both were fitted on
these charts, so this is not an independent test. On the user's 4.67 photos, Oranges touched
0.17% and 0% of pixels; Golden browns touched 5-6% (darker skin, browns, wood) and turned them
about 9-10° towards yellow.

**Where yellow is lost.** Both real charts put yellow and orange-yellow 12-17 chroma units below the
real M9. The ePhotozine tungsten JPEG clips those patches, so its values are lower bounds: a real M9
is at least that saturated. The LeicaRumors daylight JPEG clips no patch. Chroma of the yellow patch,
app minus real M9:

| Sensor model in the harness | Tungsten | D50 | D65 |
|---|---|---|---|
| Exact M9 ColorMatrix round trip | −4 | +9 | +8 |
| Data-sheet K matrices, no correction | −7 | +5 | +6 |
| Data-sheet K matrices + shipped H | −17 | −18 | −12 |
| Data-sheet curves, no correction | −6 | +5 | +6 |

The M9 processing itself reproduces real M9 JPEGs from real M9 DNGs (ΔE 0.44 on 11 pairs), and
the data-sheet model without H gives yellows close to the real M9. The loss comes from H. Its blue
row (0.076 R + 0.107 G + 0.817 B) puts about a fifth of red and green into blue, and yellow's
saturation is its lack of blue. H was fitted on the 11 unclipped tungsten patches only, so no
yellow or orange patch constrained it. H takes 10-23 chroma units from yellow, and 3-20 from
orange-yellow, yellow-green and orange; in daylight it also turns dark skin 11-13° and orange 8°
towards red.

**One correction fitted on both charts.** Gauss-Newton fit at Standard, rendered each round:
tungsten 11 unclipped patches in full, tungsten 7 clipped patches as chroma lower bounds only,
daylight 18 colours under D50 and D65 at half weight each. Six rounds; the last still improved the
cost by about 1%. Rows [1.014 0.110 −0.124], [−0.004 1.171 −0.167], [0.032 0.096 0.872].
Median ΔE76 (tungsten over the 11 unclipped patches, daylight over all 18), held-out by
linearised leave-one-out in brackets:

| Correction | Tungsten | D50 | D65 | Yellow chroma vs M9 (T / D50 / D65) |
|---|---|---|---|---|
| None | 9.03 | 7.42 | 9.00 | −7 / +5 / +6 |
| Shipped H | 7.85 | 7.46 | 7.57 | −17 / −18 / −12 |
| Joint fit | 7.94 (8.14) | 4.72 (5.11) | 5.23 (5.25) | −8 / −1 / +4 |

- Daylight improves by about 2.3 ΔE, held out; yellows, orange-yellow and orange come back to
  within 1-4 chroma units of the daylight chart, and blues lose most of H's shortfall.
- Tungsten is level overall, but light skin turns back to +12° (H: +6°) and orange to +8° (H: +1°).
  Yellows stay at least 8 units short of the clipped tungsten values, as with no correction.
- Greens stay too strong in daylight (+10/+14, as with no correction) and are the weakest
  held-out colours (11.7/15.4) along with cyan.

Nothing in the app was changed.

Limits: two published JPEGs of unknown settings (the daylight one may be a Lightroom conversion);
one chart counted under two illuminants; an idealised phone, so the phone's own colour errors,
including how it records yellows, are not included; simulated chart spectra and illuminants.

### Skin-protected refits (20 December 2026)

Same harness. Requirement: neither skin patch may end up worse than shipped H under any light.
Skin patches at triple weight, plus a steep penalty whenever a skin patch's error exceeds H's.
Errors below are ΔE76 against the real chart, held-out (linearised leave-one-out) in brackets.

| Correction | Light | Dark skin (H) | Light skin (H) | Yellow chroma (H) | Median (H) | Colour vs H |
|---|---|---|---|---|---|---|
| One for all lights, rows [0.994 0.094 −0.088] [−0.012 1.157 −0.145] [0.060 0.094 0.846] | tungsten | 4.0 (4.3) | 9.2 (7.8) | −12 (−17) | 7.22 (7.85) | 1.04 |
| | D50 | 3.9 (4.7) | 6.3 (5.3) | −8 (−18) | 5.33 (7.46) | 1.10 |
| | D65 | 3.0 (4.4) | 5.3 (5.1) | −1 (−12) | 5.69 (7.57) | 1.10 |
| Lamp only, rows [1.270 −0.184 −0.086] [0.028 0.950 0.022] [0.114 −0.275 1.161] | tungsten | 3.6 [4.2] (4.3) | 5.0 [5.7] (7.8) | −3 (−17) | 5.04 [5.47] (7.85) | 1.17 |
| Daylight only, rows [0.924 0.084 −0.009] [−0.016 1.166 −0.150] [0.056 0.110 0.834] | D50 | 3.4 [3.3] (4.7) | 6.4 [8.7] (5.3) | −9 (−18) | 4.96 [3.72] (7.46) | 1.08 |
| | D65 | 3.5 [2.3] (4.4) | 5.9 [8.2] (5.1) | −3 (−12) | 5.61 [5.18] (7.57) | 1.08 |

- Under lamp light a separate correction meets the requirement: both skin patches better than H,
  held out included, and the yellows come back. It also raises overall colour by about 17%, to
  match the tungsten chart. If that review used a stronger saturation setting than the daylight
  one, part of that rise is the reviewer's setting rather than the M9.
- In daylight no correction of this form meets it. Starting from H with light skin held at H's
  error, the fit recovered no yellow at all (−17 / −12). Every version renders the daylight light
  skin patch too yellow (H +10° / +17°, the daylight-only fit +20° / +22°), and both charts agree
  on that direction (tungsten +6°).
- A local adjustment turning light skin towards pink would act opposite to Golden browns on
  darker skin, the two-tone effect that halved Golden browns in 4.29.

Nothing in the app was changed.

## 4.68: yellow fix as a comparison JPEG (20 December 2026)

4.68 (patches/m9yellow468) adds the lamp-only correction and the daylight yellow lift behind a
compare switch that is off by default. With the switch on, each M9 photo saves a second JPEG,
B_YellowFix, from the same RAW. The README has the check on the 4.68 renderer itself.

The lamp share is set by the photo's render white, not the light's colour temperature. The M9
keeps some lamp warmth, so lamp-lit photos render whiter than the lamp: the real tungsten chart's
grey-matched white reads 3346 K, and the user's lamp photos from 4.31 to 4.67 read 3100–3900 K.
Daylight renders lower than the light: the LeicaRumors chart reads 4707 K under D50 and 6058 K
under D65, and a midday photo read 5426 K.

A first ramp of 2856–5000 K, set from the lights' own temperatures, gave the D50 chart 8% of the
lamp correction. Light skin there went from ΔE 6.5 to 7.3, and the yellow lift was not the cause:
it left skin unchanged. The ramp is now full at 3400 K and zero at 4400 K. With that ramp, both
skin patches are unchanged under D50 and D65. Under tungsten, dark skin improves from 6.0 to 4.3
and light skin from 9.3 to 3.7. Yellow improves under all three lights.

## 4.72: the yellow lift keeps hue (20 December 2026)

In the user's 4.71 photos, the 4.68 lift turned golden yellows about 10° towards lemon: flowers
from h89 to h96–98, a yellow toy car from h86 to h96 (Lab hue). The 9° turn came from the
LeicaRumors daylight chart alone. Compared like-for-like with grey-matched simulations, that chart
renders orange about 11°, orange-yellow about 10° and yellow about 4° further towards yellow than
the app. The ePhotozine tungsten chart shows no such turn (−1 to −2°). Both charts agree only on
richness: the M9's yellows are 12 to 18 chroma stronger than the app's.

4.72 (patches/m9yellow472) keeps that agreement and drops the turn. The gain at full weight goes
from 0.25 to 0.35, fitted to the daylight chart's yellow and orange-yellow chroma under D50 and D65.
The turn goes from 9° to 2°, which only cancels the 2° that a pure Cb/Cr gain moves Lab hue
towards orange. Over every colour the lift touches at half weight or more, Lab hue now moves
−1.1 to +2.3° (5th to 95th percentile). On the daylight chart, orange yellow scores ΔE 12 with
4.72, against 3 with 4.68, because that chart wants the turn. Yellow scores about 5–6 with both.
Whether the M9 turns orange-yellows in daylight is still open. The README has the figures.
