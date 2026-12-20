# M9Cam 4.72 · M9 yellow fix refit

Based on 4.71. The package is unchanged and the version code is 27485. As in 4.68, nothing changes unless **Compare yellow fix** is turned on. It is in the M9 settings and off by default. With it on, each M9 shot that saves a JPEG saves A_Current (unchanged) and B_YellowFix, from the same RAW.

Only the daylight part of B_YellowFix changes: the lift that raises strongly saturated yellows in the final encoded Cb/Cr plane. The lamp correction, the blend between the two parts (full lamp at 3400 K and below, full lift at 4400 K and above), the lift's window and the gamut limit are unchanged.

## Why

The 4.68 lift raised saturated yellows by up to 25% and turned them up to 9° towards yellow. In the user's 4.71 photos (20 December 2026), B turned golden yellows about 10° towards lemon. Figures are Lab hue h and chroma C, measured on the JPEGs:

| Subject | A_Current | B_YellowFix (4.68 lift) | Phone's own camera |
|---|---|---|---|
| Flowers on a window sill | h89 C55–59 | h96–98 C60–66 | h84 C56 |
| Toy car, first photo | h86 C66 | h96 C70 | h85 C64 |
| Toy car, second photo | h90 C72 | h100 C80 | — |

The two real M9 charts agree on how much richer the M9's yellows are: 12 to 18 chroma units stronger than the app's. They disagree on hue. The daylight chart (LeicaRumors 2012) renders orange about 11°, orange-yellow about 10° and yellow about 4° further towards yellow than the app. The tungsten chart (ePhotozine) shows no such turn: −1 to −2°. Both comparisons are like-for-like. The app's chart simulations were matched to each real chart's greys (ΔE 0.51 at D50, 0.97 at D65, 2.44 under tungsten), so a colour cast in either real chart is reproduced on both sides. The 4.68 turn came from the daylight chart alone.

So the refit keeps only what both charts agree on. It adds richness and holds hue.

## What changed

| | 4.68 | 4.72 |
|---|---|---|
| Gain at full weight | 0.25 | 0.35 |
| Turn at full weight | 9° towards yellow | 2° |

A pure Cb/Cr gain moves Lab hue about 2° towards orange. The 2° turn only cancels that. The gain is fitted to the daylight chart's yellow and orange-yellow chroma under D50 and D65.

Native renderer (`yellowLift468` in m9color_jni.cpp) and Java fallback (`M9YellowFix468`) change together. The sidecar block `m9YellowTest468` now records `liftRevision` (`M9YELLOWLIFT472`), `liftGain` and `liftTurnDeg`. The menu summary now says yellows are made richer in daylight, keeping their hue.

## Check

The daylight chart, simulated under D50 and D65 at Standard saturation and contrast, against the real M9 JPEG. ΔE, then Lab hue and chroma:

| Patch | Real M9 | Off | 4.68 lift | 4.72 lift |
|---|---|---|---|---|
| Orange, D50 | h78 C59 | 12.5 (h67 C52) | 10.2 (h68 C55) | 11.6 (h67 C56) |
| Orange yellow, D50 | h94 C69 | 19.8 (h84 C52) | 3.1 (h93 C67) | 12.2 (h84 C68) |
| Yellow, D50 | h101 C75 | 18.7 (h97 C57) | 5.1 (h105 C73) | 5.1 (h98 C74) |
| Orange, D65 | h78 C59 | 12.8 (h66 C53) | 10.6 (h68 C55) | 12.0 (h66 C56) |
| Orange yellow, D65 | h94 C69 | 18.3 (h84 C55) | 3.3 (h92 C69) | 13.0 (h83 C70) |
| Yellow, D65 | h101 C75 | 13.3 (h97 C63) | 6.6 (h105 C79) | 6.3 (h98 C79) |

Only orange, orange yellow and yellow change. Both skin patches and every other patch are untouched. On this chart, orange yellow scores worse with 4.72 than with 4.68, because this chart wants the 10° turn that 4.72 leaves out. That is a choice, not a fit result: the tungsten chart and the user's photos do not support the turn.

Over every in-gamut colour that the lift touches at half weight or more, Lab hue moves −1.1 to +2.3° (5th to 95th percentile, largest 2.7°). With the 4.68 values it moved +4.5 to +11.3° (largest 12.2°).

The new lift was applied offline to the user's A_Current JPEGs. The same offline lift with the 4.68 values reproduced their actual B_YellowFix files to a median of 1.0–1.5 codes.

| Subject | A_Current | 4.72 lift |
|---|---|---|
| Flowers | h89 C59 | h89 C67 |
| Toy car, first photo | h86 C66 | h87 C72 |
| Toy car, second photo | h90 C72 | h91 C80 |

Faint colours (Lab chroma below 30) touched: 0.00–0.01% of each frame.

Tests: M9YellowFix468Test now has 13 tests, M9YellowMenu468Test 2. The new `liftKeepsTheHueOfEveryYellowItRaises` walks an sRGB grid. For every colour at lift weight 0.5 or more, it checks that Lab hue moves at most 3° and chroma falls by at most 1.5. The native and Java lifts were compared on 200,000 random Cb/Cr pairs, 25,594 of them lifted. The largest difference was 5.7e-14.

## Limits

- The gain rests on two real chart JPEGs, one of each light. The lamp part still rests on the one tungsten chart.
- At the edge of the gamut (blue 0 with red 255, for example 255,160,0), the 2° turn alone costs up to 1.2 chroma. 4.68 cost up to 4.5 there.
- Whether the M9 turns orange-yellows towards yellow in daylight is not settled. The daylight chart says about 10°, the tungsten chart says no. 4.72 holds hue. If more real M9 daylight JPEGs show the turn, it can be added back.
- Indoor whites leaning yellow are a separate problem and this stage does not address it: below EV 8 the M9 estimator has no share in the white.
