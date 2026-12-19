# Coloured blocks and the return to phone RGB

19 December 2026 · Follow-up to [the native calibration test](BACKGROUND.md)

**Decision** — Keep the projection in diagnostics. Coloured blocks can veto a bad choice, but the same test can reject useful corrections. For the next experiment prioritise the step that converts the M9 white back into phone gains.

## Where the skin shift appears

A forced replay applied both projections on the same 20 RAW grids with the same 24 earlier neutral observations. Eleven frames have a sampled skin region, seven have a candidate grey and one has a light card patch. Some frames contribute to more than one category. The simulated change was deliberately applied to every frame in this section to expose the mechanism. The guarded decision would have selected only one of them.

| Mean over measured regions | Original | Change estimator inputs only | Change inverse mapping only | Change both |
|---|---:|---:|---:|---:|
| Skin hue, 11 regions | 49.50° | 52.37° | 43.80° | 47.50° |
| Lamp skin hue, 3 of the 11 | 35.91° | 38.91° | 27.91° | 31.95° |
| Lamp grey b*, 7 regions | +1.58 | +2.58 | −1.36 | −0.39 |
| Uncertified card b*, 1 patch | +9.47 | +9.47 | +8.55 | +8.55 |

Lower hue here means redder. Positive b* means yellower. These are changes in rendering. Absolute skin error is unknown. The two middle columns deliberately cross two different transforms to isolate the steps. Neither is a proposed camera pipeline.

For each observation we separated four changes. The eligibility term includes entering and leaving the set of valid blocks. Within the common set we changed the class labels separately from the block coordinates used for class means. The fourth change is the inverse projection of the final virtual M9 white. The firmware-derived weights, limits and standard colour path are the same for every combination. We averaged each change over every ordering of the four interventions, so their contributions add up even when the stages interact.

| Contribution to mean skin hue | All 11 | Three lamp regions |
|---|---:|---:|
| Accepted block set | −0.03° | 0.00° |
| Class labels | +0.26° | −0.68° |
| Block coordinates | +3.09° | +4.17° |
| Inverse projection including the resulting colour lookup | −5.32° | −7.44° |
| Net paired change | −2.00° | −3.95° |

Rounding explains small differences in sums. The inverse projection had the largest absolute contribution for nine of 11 skin regions, all three lamp regions and all seven candidate greys. With the renderer's colour conversion matrix frozen at its original value for each frame, its mean contribution was still −4.35° for skin and −7.05° for the lamp subset. It remained largest in nine of 11. This isolates a substantial gain effect even when the downstream lookup is held still.

On the one selected indoor frame, the estimated position moved from (156,115) to (163,124). With the original inverse mapping the predicted skin hue rose from 42.32° to 43.73°. Applying the candidate inverse as well took it to 40.53°. Grey b* went from +2.01 to +3.99 and then +1.40. A neutral-looking surface on its own does not validate skin colour.

[Regional aggregates](evidence/region_summary.csv) · [One selected case](evidence/indoor_summary.csv) · [Factorial test code](effects.py)

## Can coloured blocks decide when to change Auto?

We added a requirement to the earlier stable majority rule. At least ten coloured blocks must support the same class transition in both new projections at all nine neutral perturbations. A valid coloured block has a channel ratio more than a factor of 1.10 from the reported neutral. The ten votes must come from the same locations across perturbations. Rejected blocks cannot vote. A second diagnostic requires at least three supporting blocks in each of at least two of eight angular sectors in log R/G and B/G relative to the neutral. Angular diversity is only a rough indication of colour variety.

| Trial group | Scenes | Stable majority used | With colour support | New fixes / new errors with colour support |
|---|---:|---:|---:|---:|
| Primary, original palette | 115 | 5 | 5 | 1,555 / 0 |
| Primary, uneven surfaces and noise | 460 | 15 | 12 | 2,832 / 20 |
| Primary, yellow removed | 115 | 5 | 0 | 0 / 0 |
| Primary, blended surfaces | 460 | 12 | 12 | 3,161 / 36 |
| Seven peer models, all four layouts | 2,310 | 11 | 0 | 0 / 0 |
| Ten additional lights per peer across layouts | 700 | 0 | 0 | 0 / 0 |

The trial count is 4,160 synthetic scenes. These reuse lights, materials and sensor assumptions. They are correlated comparisons. The candidate acted on 29 scenes, all D55 in the primary family. The peer result is complete abstention. In the original 231 balanced peer cases it prevented 810 new errors under LED-V2 while losing 270 possible fixes in one mixture.

The original daylight scene contained 41 repetitions of one yellow material. All 41 voted for the change. With that material removed, the same source white still needed 270 grey corrections, and no coloured blocks voted. In this reduced scene the smooth candidate exactly reached the virtual target (287,266). On a separate peer mixture with alternate surfaces, correcting 270 assignments increased the final white gap from 21.58% to 24.95%. Better block accuracy alone is insufficient.

On the phone data no frame passed using native metadata alone. One passed using stream history, with 33 stable colour votes. It did not pass the two-sector criterion. The more restrictive criterion also eliminated the original D55 success. The thresholds were explored on known failures and have no independent validation.

[All rules and layouts](evidence/support.csv) · [Every stable case](evidence/flagged.csv) · [Controlled class and coordinate swaps](evidence/interventions.csv)

## What keeping the same surface tells us

The earlier neutral example compared LED-V2 against positive mixtures of D55, D75, FL9 and A chosen to match each response model's native white. With the **same** eight materials under both lights, the blue patch showed a 7.92–10.21% maximum chromaticity ratio difference across the five models. Yellow showed 1.43–2.55%. That makes blue worth including in a controlled test. It does not establish a universal blue threshold or identify the spectrum of a webcam card.

On the wider set of paired sources with native neutrals within 5%, a fixed-surface change above 2% occurred for 11 of 18 peer pairs with different grey classes and all 37 pairs sharing a grey class. The test can detect a lighting difference even when the virtual class should stay the same. Pairs share sources. These cutoffs are sensitivity checks.

When surface identities may change, a stronger counterexample is possible. Use eight nonnegative material mixtures under LED-V2. Under the matching light mixture, adjust the material weights while preserving their sum and all three sensor channels. All coefficients stay positive. The 270 grey and 330 coloured blocks then give exactly the same 600 integer RGB triplets at the same positions and brightness. Yet the virtual reference gives different classes to all 270 grey blocks in three of five source assumptions. This deliberately constructed case establishes ambiguity with unknown materials. It gives no estimate of everyday frequency or physical M9 accuracy.

[Matched inputs](evidence/matched.csv) · [Unchanged surfaces](evidence/fixed_surfaces.csv) · [Wider paired test](evidence/pairs.csv)

## Next discriminating experiment

The incremental gain experiment is [complete](TRANSFER.md). The physical comparison still needs matched captures.

Keep the original production route untouched. Use the same forced scene and anchor the original starting phone white. Compare the incremental M9 gain change in virtual M9 space against the equivalent relative change mapped back into the phone channels. Include an identity test with identical starting and ending virtual whites, a round trip for a neutral, then each sampled colour. Hold the colour matrix fixed first and then allow its usual lookup. Separate movement of the starting neutral from movement due to Auto. Reject any method whose apparent advantage disappears with a different source model, lamp or palette.

For a physical check, use the same grey, blue and yellow surfaces in fixed positions under daylight, a warm LED and an incandescent source. Include a stationary skin sample. Compare measured white and Auto on a physical M9 with the phone's native RAW grid. Repeat with yellow covered. Record which app white path actually ran. Do not train on the final lamp or second physical stream.
