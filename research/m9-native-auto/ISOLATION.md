# Why the M9 skin result changes across sensors

19 December 2026 · Offline research · [Project handoff](README.md) · [Reproduce the tests](#reproduce-the-tests)

**Keep the app unchanged.** The previous comparison combined a skin test on one calibration with a different palette, set of lights, output transform and M9 reference on seven other simulated sensors. The controlled comparison shows no fixed trade-off between skin and other colours. Three effects explain the change in direction.

1. The new projection changes which colour zones receive samples. The M9 estimator then changes the weights for the entire scene.
2. The same Auto decision can offset a bias in one rendering matrix and amplify a bias in another.
3. The mix of surfaces in a scene and the assumptions used for the reference affect which decision scores best.

All results here use the project's no-flash M9 estimator. The colour comparison uses the archived Standard sRGB calculation with the local 1.216 matrices and tone curve. Error is mean Euclidean distance in the a* and b* plane after 8-bit rendering. It excludes lightness. Smaller is better. These are model comparisons. We have no paired physical M9 portrait for the phone scenes.

## Separate the starting white from colour response

For the recorded RAW neutral n, write each projection M as a starting white M n and a balanced response B. Here `B = diag(1 / (M n)) M diag(n)`. We independently swapped these between the original P and the two-reference Q, with the same green exposure. Every input went through the original class map, brightness weights, area weights, blend and final limit. No Adobe profile, camera identity, lamp label or skin detector entered Auto.

A second independent switch controls the inverse that maps the final M9 white back to a phone neutral. There are four input options and four inverse options. The first table keeps the original archived skin frames and the exact exposure convention from [the previous study](TRANSFER.md). Each row changes just the indicated component.

| Change | Original | Change input to Auto only | Change inverse only | Change both stages |
|---|---:|---:|---:|---:|
| Starting white, 15 skin conditions | 6.26 | 5.30 | 8.51 | 6.90 |
| Colour response, same 15 | 6.26 | 4.30 | 6.21 | 3.89 |
| Starting white, earlier 2,310 peer simulations | 6.27 | 6.16 | 6.49 | 6.35 |
| Colour response, same 2,310 | 6.27 | 6.68 | 6.41 | 6.80 |

On the earlier peer palette, 0.405 of the 0.533 colour loss came from the input to Auto. The remaining 0.128 came from the inverse. These are marginal changes averaged over the two possible orders. Even when the Auto endpoint stayed the same in 679 cases, the new inverse raised colour error from 5.16 to 5.22.

[Skin replay](evidence/split_skin.csv) · [Peer Standard replay](evidence/split_return_lab.csv) · [Linear control](evidence/split_return_linear.csv) · [Equations](split_return.py)

## Class boundaries drive the decision

We held the starting white fixed and separated four changes in all 24 orders. A negative contribution reduces error. The class effect includes the resulting area weights and class means. The coordinate effect changes positions within the chosen classes. The four terms add to the paired difference before rounding.

| Contribution to error | Earlier skin, current conversion | Earlier peer palette |
|---|---:|---:|
| Blocks entering or leaving the usable set | 0.000 | −0.003 |
| Class assignments | −2.386 | +0.432 |
| Coordinates within classes | +0.208 | −0.026 |
| Inverse, including any lookup change | −0.194 | +0.130 |
| Total | −2.372 | +0.533 |

Moving just the class labels reproduced almost the entire original skin improvement, from 6.26 to 3.90. The corresponding peer colour error rose from 6.27 to 6.69. The four-way allocation distributes interactions differently from the two-stage calculation.

**A 3500 K example.** In the same simulated blackbody scene, 66 repetitions of one patch changed class. The reference class was 13 and the reference end position was (195, 171).

| Response model | Class before → after | Auto position before → after |
|---|---|---|
| Galaxy S20 | 0 → 13 | (220, 186) → (197, 168) |
| iPhone 11 | 13 → 0 | (196, 168) → (219, 184) |

Class 13 affects other zones through its area. On the S20 model the weights for classes 6 and 8 fell from 69 and 34 to 53 and 18. On the iPhone 11 model they rose in the opposite direction. This happened before the final limit. All camera names identify simulated spectral responses.

**A fallback test.** Under the synthetic Rose4000 light, a class 0 to 9 change in the iPhone 8 example took the total weight from 283 to zero. Auto fell back to (270, 220) and the outside blend fell from 45 to zero. Keeping the original result whenever the change eliminated all positive weight caught 12 severe failures. The overall score moved from 6.80 to 6.71. Removing the entire Rose4000 family of cases still left a loss of 6.32 to 6.67 on the other 32 lights. The fallback was designed after inspecting these errors.

[Four-way attribution](evidence/colour_causes.csv) · [Zone traces](evidence/zone_examples.csv) · [Fallback test](evidence/support_veto.csv)

## Is the renderer compensating for a bias?

We replayed the exact same two sets of phone whites through different colour conversions. Each row compares the original projection with changing colour response at both stages. The 15 cases are five plausible responses for one metadata set under D50, FL11 and LED-RGB1.

| Output conversion | Original | Revised | Change |
|---|---:|---:|---:|
| Archived app conversion | 6.26 | 3.89 | −2.37 |
| App matrix lookup frozen at the reported white | 6.19 | 3.87 | −2.32 |
| App conversion with the historical chart multiplication removed | 4.17 | 4.53 | +0.37 |
| Balanced native conversion | 5.03 | 6.38 | +1.35 |

The chart multiplication is enough to reverse the sign of this comparison. Freezing the lookup has little effect. Under D50 the app's signed skin b* error went from −5.74 to +0.19. The native conversion went from +1.27 to +9.97. A yellowward movement helped the first and overshot in the second. These signed errors are relative to the simulated target.

There is also a genuine improvement in the grey predicted by these cases. In a control we replaced each rendered surface response with the target surface times the renderer's own linear grey, preserving its white and scale. Native skin error in that control fell from 5.82 to 2.92. With the actual simulated surface response it rose from 5.03 to 6.38. A better grey need not produce better skin.

[Bias controls](evidence/gain_bias.csv) · [Calculation](gain_bias.py)

## Compare identical scenes across sensors

We rebuilt 1,140 skin spectra, 24 chart patches and three greys for each of five primary response assumptions and seven peer response models. All 324 sensor/light whites agree with the archived inputs to 1e−10. Thirty-five archived skin and chart cases agree to 2e−6 per channel. Green is now normalised consistently across sensors. The previous 3.89 becomes 3.90 in this comparison.

Four anchor lights are excluded from the main 23. For each light the 600-block grid uses 270 greys, 180 skin samples and 150 repetitions of chart patches 3–12. Scoring uses the other 960 skin samples, six separate colours (13–18) and a 20% grey at the main 0.5× level. These are correlated repeated measurements.

The main reference uses the project's KAF-18500 spectral shape for balanced colours and the M9 matrix at the scene white. All models below use their own original balanced native rendering matrix. The starting white stays fixed.

| Seven peer models × 23 lights | Skin | Six chart colours | Grey |
|---|---:|---:|---:|
| Original | 9.36 | 8.85 | 8.10 |
| Revised colour response into Auto only | **8.96** | **8.70** | **7.55** |
| Revised inverse only | 9.72 | 9.04 | 8.72 |
| Revised response at both stages | 9.28 | 8.85 | 7.98 |
| Revised starting white only at both stages | 9.80 | 9.04 | 8.61 |

The input-only change reduced each model's mean error in all three columns. The colour change at both stages helped mean skin on six of seven models and mean chart colour on four. At the individual light/model level, skin improved 74 times and worsened 87 times. A few larger improvements drove the average.

**Scene content.** Replacing the 180 skin blocks with additional chart colours retained the grey count and all scoring samples. The joint colour change then raised skin error from 9.26 to 9.80 and chart error from 7.55 to 7.73. We also changed the phone and reference grids separately. For chart error, changing the phone's grid added 0.396 to the effect of the correction and changing the reference grid offset 0.215. These are order-averaged differences. Changing what the estimator sees materially affects the result even with identical scoring colours.

**Reference and exposure.** Keeping the mixed scenes but modelling target surfaces through XYZ and the M9 matrix increased peer skin error from 8.29 to 8.63 and chart error from 5.67 to 5.91 for the joint colour change. Under the KAF target, doubling scoring exposure from 0.5× to 1× changed the mean skin effect from −0.08 to +0.11. The estimator did not receive a different exposure. The ranking depends on how we model the target and where the colours land on the tone curve.

[All comparisons](evidence/common_results.csv) · [Per model and light](evidence/common_details.csv) · [Inputs and class errors](evidence/common_stages.csv) · [All 16 combinations](evidence/common_cross.csv) · [Grid substitutions](evidence/scene_effects.csv)

## Phone samples and next decision

The replay forced the no-flash estimator on 20 archived phone grids from one calibration. The earlier 4.63 selector gave it zero weight in those scenes. With the same 24 earlier white observations and the archived output conversion, the following are directional changes only.

| Change | Three lamp skin regions, mean hue | Seven candidate greys, mean b* |
|---|---:|---:|
| Original | 35.91° | +1.58 |
| Starting white at both stages | 33.19° | +0.12 |
| Colour response at both stages | 36.11° | +1.58 |
| Colour response into Auto only | 39.99° | +2.03 |
| Both changes at both stages | 31.95° | −0.39 |

Lower angles here mean redder skin. Without the history adjustment the input-only change shifted lamp hue by +0.71° instead of +4.08°. Neither a fixed hue correction nor a universal temperature offset follows from these results.

**Next experiment.** Preserve the original starting white and inverse. Test the revised input response against the original on matched physical captures. Log class transitions, weights and the production selector. Include the same grey, blue, yellow and skin under measured white and Auto on a real M9 plus phone RAW. Repeat while changing the area of one coloured patch, hold exposure and lighting fixed, and reserve another physical camera and lamp for validation. The input-only result still lost on the earlier peer palette (6.27 to 6.68), so it remains a diagnostic.

[Phone controls](evidence/region_controls.csv) · [Why the selector matters](BACKGROUND.md)

## Reproduce the tests

From this branch, use Python 3.10+ and NumPy. The compact command checks the published arithmetic. The second also regenerates the old 2,310 comparisons in linear RGB.

```shell
cd research/m9-native-auto
python check_isolation.py --quick
python check_isolation.py
```

The full replay ran on Python 3.12.16, NumPy 2.3.5 and openpyxl 3.1.5. It imports local numerical code from the owner's verified archives. Keep these inputs outside the checkout and check [the archive digests](private-archives.sha256). No step requires an Android build. The optional parameters extend the public test.

```shell
python check_isolation.py \
  --archive /path/to/M9_Native_Auto_Tests \
  --gain-archive /path/to/M9_Gain_Order_Tests \
  --firmware /path/to/m9-1_216.decrypted.upd \
  --spectra /path/to/numeric-inputs --jobs 4
```

Omit `--spectra` to skip the new common-material reconstruction. Only that reconstruction requires openpyxl. The scripts read the owner's existing local 1.216 image for Standard colour and tone. See [the original replay guide](REPLAY.md) for input conventions, checksums and the earlier scene design.

### Numeric inputs for the common comparison

Use the exact raw file bytes at the linked revisions. Place the following files in the directory given to `--spectra`. The [loader](spectral_inputs.py) checks hashes and reads only numeric data literals from the three Colour files. It samples at 10 nm intervals from 360 to 740 nm. Retain the source file names of the seven sensor CSVs.

| Local name | Input and revision |
|---|---|
| skin.xlsx | [Xiao et al. reflectances via SkinOptics](https://github.com/victorportog/skinoptics/blob/524426e7c4bd5026fbb116f3d9ffbbb22ea9d75c/skinoptics/datasets/spectra/Xiao2016/skindatabaseSpectra/skin_spectra_data.xlsx) |
| observer.py | [Colour standard observer data](https://github.com/colour-science/colour/blob/fd4f08c8e08baed1349a73abf05ec7eac24debd4/colour/colorimetry/datasets/cmfs.py) |
| light.py | [Colour illuminant data](https://github.com/colour-science/colour/blob/fd4f08c8e08baed1349a73abf05ec7eac24debd4/colour/colorimetry/datasets/illuminants/sds.py) |
| chart.py | [Colour BabelColor Average data](https://github.com/colour-science/colour/blob/fd4f08c8e08baed1349a73abf05ec7eac24debd4/colour/characterisation/datasets/colour_checkers/sds.py) |
| Seven Tominaga CSVs | [Published response files](https://github.com/COLOR-Lab-Eilat/Spectral-sensitivity-estimation/tree/e9958089605676c27437ea98665490d40f104d5d/data/ground-truths) listed in [sources.csv](evidence/sources.csv). Responses outside 400–700 nm are set to zero. |
| responsivity.csv | Root of the private M9_Sensor_Evidence.zip. Contains five hypothetical camera curves and the project's digitisation of the onsemi KAF-18500 response. The latter is weighted by wavelength for radiant input. |

The skin selection preserves first occurrence among distinct spectra, using the previous first SHA-256 byte below 64 on little-endian float64 measurements. It counts measurements, not unique people. All inputs are used for simulation and evaluation only. The experimental white and response projections use the camera matrices and neutral. The optional secondary chart fit uses the first six of the ten input patches at A and D65, separate from the six scored colours. The nominal target uses the M9 matrix for the starting white, while the qeWhite control derives that white from the digitised response. Neither measures an individual M9's optical stack.

### Files to change for the next experiment

- [split_return.py](split_return.py) crosses the four estimator projections with the four return projections. [common_test.py](common_test.py) repeats them on the matched spectral scenes. Its all23 group includes the original three and the other 20, excluding A, D65, LED-B1 and LED-B5. The older peer split uses 33 lights and a different palette.
- [gain_bias.py](gain_bias.py) preserves the grey response when substituting ideal surface colours. Its squared-error columns split the change into the squared step and twice its inner product with the original grey and surface residuals. The main tables use unsquared distances.
- [colour_causes.py](colour_causes.py) changes one stage at a time on the same grid. [zone_weights.py](zone_weights.py) records the 3500 K and tint examples. [scene_test.py](scene_test.py) changes the phone and reference grids independently, holding the scored samples fixed.
- [region_controls.py](region_controls.py) checks 32 previously published regional summaries before reporting the new measurements. The public [consistency checks](check_isolation.py) compare the two-stage, four-stage and palette tables.
