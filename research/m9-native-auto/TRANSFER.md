# M9 Auto and the starting white

19 December 2026 · Offline study · [Resume the project](README.md) · [Run the tests](REPLAY.md)

**Keep production unchanged.** In the simulated D55 failure, the grey and yellow patches needed different corrections. The native matrices could make both corrections, but applying them unconditionally damaged other sensors' results. The best skin result on one calibration also failed to generalise. A separate change to the way the renderer applies the original Auto decision gave a small, more consistent improvement.

## Which part of the projection changes the class?

We split each linear projection into the virtual M9 white it predicts for the recorded RAW neutral and its response to colours relative to that neutral. We swapped one part at a time, preserved the green exposure and ran the same no-flash estimator from the start. The tests use native A and D65 metadata and the reported neutral. The algorithms have no access to a scene name, phone identity, Adobe profile, reference class or skin mask.

| Balanced scenes | Original | White only | Colour response only | Both |
|---|---:|---:|---:|---:|
| D55, grey errors per 270 blocks in each of five runs | 270 | 0 | 270 | 0 |
| D55, yellow errors per 41 blocks in each run | 41 | 41 | 0 | 0 |
| D55, mean final white gap | 6.48% | 3.50% | 15.50% | 0.26% |
| Primary, 115 scenes, all block errors | 34.39% | 32.02% | 29.81% | 28.16% |
| Seven other models, 231 scenes, all block errors | 25.59% | 25.16% | 26.73% | 26.83% |
| LED-V2, new grey errors across seven models | 0 | 810 | 0 | 810 |

Correcting only yellow made the final D55 decision worse. The 810 errors are three sets of 270 repeated greys. The white-only change reduced average classification error in both groups while retaining that LED failure. Across all 231 peer cases it fixed 1,080 grey assignments and broke 1,350. Its net improvement came from coloured blocks. A class count alone cannot establish better skin or white balance.

[Classification table](evidence/split_classes.csv) · [Paired experiment](split_classes.py) · [Earlier identical-input counterexample](FINDINGS.md#what-keeping-the-same-surface-tells-us)

## Where should the gain go?

Let `N` divide an RGB triplet by green. Let `n` be the phone's as-shot neutral, `P` the original projection and `Q` the two-reference candidate (`mid_both`). For either projection `M`, the starting white is `w = N(M n)`, the final Auto white after limiting is `t`, and the corresponding phone white is `f = N(inv(M) t)`. Subscripts 0 and 1 indicate P and Q. Products and divisions between white vectors are channel by channel.

The renderer divides RAW by a white `v`, applies the balanced conversion `J(v)`, then applies gain `g` before M9 Standard colour and tone. Writing the same inverse around the original phone white gives exactly the same result. For `B = diag(1 / (M n)) M diag(n)`, we verified `n × N(inv(B) (t / w)) = f`. We also checked identity, equal decisions, scale invariance, neutral round trips and unchanged projections.

| Method in the tables | Starting phone white v | Gain g |
|---|---|---|
| recorded | n | 1 |
| original / direct | f0 / f1 respectively | 1 |
| originalVirtual / fullVirtual | n | w0/t0 or w1/t1 |
| decisionPhone | f0 × f1 / N(inv(Q) t0) | 1 |
| decisionVirtual | f0 | t0/t1 |
| originalBasis | n × N(inv(B0) (t1/w1)) | 1 |
| matchedOriginal / matchedDirect | n | 1 / N(J(n) (f/n)) for f0 or f1 |

The matched methods choose gains that make the selected phone white neutral after the renderer's actual conversion. With J equal to B0, matchedOriginal and originalVirtual coincide. With different matrices they can diverge. On seven lamp frames, fullVirtual left **6.58%** average channel imbalance when fed the selected f1 itself. This is the maximum multiplicative R/G or B/G deviation per frame, averaged over frames. MatchedDirect gives zero by construction. A real grey can still have a cast.

[Transfer equations and controls](transfer.py) · [Starting-white checks](evidence/anchor_test.csv)

## What happened on the phone and the physical M9?

We forced the estimator on 20 archived phone grids. In the earlier 4.63 selector replay it had zero weight on all 20. The table uses 24 preceding neutral observations, the usual renderer lookup, Standard sRGB and no optional warmth or skin rotation. We reproduced 76 previous regional endpoints across the history and as-shot runs. The selected frame is the only one that passed the earlier colour-support rule with history. None passed without history.

| Method | Selected skin hue | Selected grey b* | Mean lamp skin hue, 3 | Mean lamp grey b*, 7 |
|---|---:|---:|---:|---:|
| original | 42.32° | +2.01 | 35.91° | +1.58 |
| direct | 40.53° | +1.40 | 31.95° | −0.39 |
| decisionPhone | 44.39° | +4.01 | 39.46° | +2.62 |
| decisionVirtual | 45.46° | +5.65 | 41.35° | +3.42 |
| originalBasis | 43.78° | +1.67 | 36.80° | +0.14 |
| fullVirtual | 34.40° | −3.71 | 15.73° | −5.84 |
| matchedOriginal | 42.97° | +2.17 | 36.47° | +1.64 |
| colourOnlyPhone | 43.77° | +3.20 | 36.11° | +1.58 |

Lower angles here mean redder skin. Positive b* means more yellow. The unchanged average grey in the last row conceals a mean absolute shift of 0.49. Using each lamp grey as a substitute starting neutral and rerunning the candidate gave 32.27° and −0.17 with the virtual gain. Those same greys helped define the input. They cannot validate it independently. Neither the webcam card nor the room temperature reading establishes an absolute target.

On four physical M9 incandescent pairs the median measured-white to Auto shift was **+6.40°** on a mannequin and **+7.73 b*** on a panel. Applying the measured ratio in M9 space predicted +5.92° and +8.14. Passing through seven hypothetical phone whites with matchedDirect predicted +3.22° and +6.14. These pairs are separate M9 exposures. No phone captured the same target.

[Phone regions](evidence/transfer_regions.csv) · [Physical control](evidence/body_transfer.csv)

## Does it transfer to other sensors?

Mean error below is the distance in the a* and b* plane after Standard rendering, excluding lightness. Lower is better. Values are neutral / colour. The primary group uses its archived renderer. The peers use their own balanced native matrices. Both groups are simulations with different palettes. Compare methods within each column.

| Method | Primary, 1,150 scenes | Peers, 2,310 scenes |
|---|---:|---:|
| original | 8.48 / 8.54 | 7.68 / 6.27 |
| direct | 7.67 / 7.47 | 8.77 / 6.74 |
| decisionPhone | 8.13 / 7.59 | 7.81 / 6.40 |
| whiteOnlyPhone | 8.65 / 8.68 | 7.78 / 6.35 |
| colourOnlyPhone | 7.57 / 7.41 | 8.79 / 6.80 |
| matchedDirect | 7.31 / 7.17 | 8.46 / 6.64 |
| matchedOriginal | 8.24 / 7.97 | 7.51 / 6.24 |

MatchedOriginal improved mean neutral error on seven of seven peers and mean colour error on five. Individual colour comparisons were close, with 1,083 better and 1,069 worse. Under ±2% channel perturbations, peer means moved from 7.98 / 6.38 to 7.76 / 6.35. With the separate chart conversion, they moved from 8.33 / 6.74 to 7.65 / 6.45 on unperturbed inputs. This is an offline control worth retaining.

[Standard results](evidence/return_lab.csv) · [Per model](evidence/return_lab_sensors.csv) · [Linear results](evidence/return_comparison.csv) · [Linear per model](evidence/return_sensors.csv)

## Skin and the starting white

The earlier archive models 1,140 skin reflectances under eight lights for five plausible responses sharing one calibration. The estimator sees 180 of them. The scores below use the other 960, the three previously held lights and 0.5× exposure. These 15 conditions share materials and calibration. The reference uses the project's virtual M9 model.

| Intervention on the original path | Mean skin error |
|---|---:|
| Estimate both whites | 6.26 |
| Supply the reference starting white and hold the original decision | 6.04 |
| Supply only the final reference decision | 8.82 |
| Supply the reference starting white and run Auto again | 3.75 |
| Supply both | 2.75 |

These supplied values are diagnostic. Rerunning with the reference white helped FL11 (5.24 to 1.99) and LED-RGB1 (7.62 to 2.13) but hurt D50 (5.92 to 7.11).

Using the available native inputs, colourOnlyPhone reached **3.89** with 14 of 15 conditions improving. ColourOnlyVirtual reached 3.78 with 13 improving. The phone method also improved the mean at 0.25× and 1×. It worsened mean colour error on all seven peer models. MatchedOriginal reached 6.13 with eight improvements and seven regressions. None of these results establishes a universal skin adjustment.

[Skin scores](evidence/skin_transfer.csv) · [Experiment code](skin_transfer.py)

## Next experiment

The [controlled comparison](ISOLATION.md) now separates the starting white, colour response and inverse mapping. The physical capture test below remains open.

Hold the original projection and Auto selection fixed. Compare the current output against matchedOriginal on the same real RAW samples. Log the actual selector weight and score neutral, skin and colour separately. Then test whether independent observations of the same grey, blue and yellow surfaces under daylight, incandescent and warm LED can distinguish the D55 benefit from the LED failure. Pair measured-white and Auto M9 captures with phone RAW, keep exposure and geometry fixed, and repeat with yellow covered. Reserve a separate physical sensor and lamp for validation. Keep the original decision when the evidence is ambiguous.
