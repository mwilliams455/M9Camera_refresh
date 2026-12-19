# Replaying the study

For the later experiments that isolate white, colour response and return mapping, use [the separate replay commands](ISOLATION.md#reproduce-the-tests).

Run from a checkout of this branch. Python 3.10+ and NumPy are sufficient for the public tests. The verified run used Python 3.12 and NumPy 2.3.5. Keep the repository directory structure. No Android build or network access is needed for the replay.

```shell
cd research/m9-native-auto
python check.py --quick
python check.py
```

The full command includes the quick checks. The quick version checks matching, fixed surfaces, interventions, aggregate arithmetic, the 416 balanced class comparisons and gain identities. The full replay also regenerates 4,160 synthetic scenes and 1,664 neutral perturbations in memory and compares the tables with the saved results. It checks eight prior summaries including classification counts, final position and gain errors. The script exits with an error if assertions are disabled. The scripts support a separate `--write` directory for intentionally generating new numerical results. Run each individual script with `--help` for arguments. Preserve the archived comparison when trying another method.

## Private controls

The public tests can run on their own. With access to the owner's private archives, locate the native test package by filename and verify the downloaded archive against [private-archives.sha256](private-archives.sha256). Keep all private inputs outside the checkout. The full optional run imports the numerical renderer code from that trusted, extracted test bundle.

```shell
python check.py --archive /path/to/M9_Native_Auto_Tests
python check.py --archive /path/to/M9_Native_Auto_Tests --firmware /path/to/m9-1_216.decrypted.upd
```

The first adds 20 grids under both source-white policies and checks 120 final positions. The second regenerates the earlier 38 regional endpoints, checks 76 endpoints covering both policies, and scores the new transfers using Standard colour and tone. To include physical M9 observations and modelled skin, supply the second trusted archive as well. Its code is imported in separate processes.

```shell
python check.py --archive /path/to/M9_Native_Auto_Tests --firmware /path/to/m9-1_216.decrypted.upd --gain-archive /path/to/M9_Gain_Order_Tests
```

The expected SHA-256 of the owner's local 1.216 image is `4f962bb7799ad9a6745ab36c2a3ba59757bfcbd205f50472ddf1b904a5756d20`. No image or RAW grid is written. Previous studies and their provenance are listed in [BACKGROUND.md](BACKGROUND.md). The private bundle contains the 4.64 Java test counterpart. It is separate from the app build on this branch.

## Code and inputs

| File | Purpose |
|---|---|
| [estimator.py](estimator.py) | Reads the published zone, default, brightness and target matrix fields from the project's [4.24 patch](../../patches/autowhite424/source.patch). Replays the no-flash stages, quantisation, limiting and output gain conversion. The patch and simulation fixture digests are pinned. |
| [native_cal.py](native_cal.py), [method.py](method.py) | Bind effective calibration, interpolate in reciprocal temperature, estimate tint and apply the two reference constraints. |
| [guard.py](guard.py), [colour_support.py](colour_support.py) | Original majority rule and new colour tests. No surface names, reference classes or lamp identifiers enter the decision. |
| [simulate.py](simulate.py) | Builds the synthetic comparisons. The modelled target is used for scoring after each decision. |
| [matched.py](matched.py), [pairs.py](pairs.py) | Equal native whites, changed and unchanged materials, and all within-model light pairs up to 5% native neutral change. |
| [private_replay.py](private_replay.py), [effects.py](effects.py) | Optional checks on archived regions, block interventions, fixed-lookup control and four-factor attribution. |
| [transfer.py](transfer.py), [split_classes.py](split_classes.py) | Gain equations, identity tests, independent white and colour changes and repeat classification. |
| [return_bench.py](return_bench.py), [return_colour.py](return_colour.py) | Public linear comparison and optional Standard rendering. |
| [return_regions.py](return_regions.py), [anchors.py](anchors.py) | Phone regions, selected-white residual and grey proxy checks. |
| [body_transfer.py](body_transfer.py), [skin_transfer.py](skin_transfer.py) | Paired body statistics and a separate skin reflectance simulation. |

The two NumPy archives store modelled linear samples only. Load with `allow_pickle=False`. The arrays are keyed by labels for analysis. The correction receives only numeric inputs. These are derived simulation fixtures, so the public run begins with the sampled signals rather than refitting the underlying spectral responses.

- **primary.npz** contains one pair of effective calibration matrices, five hypothetical responses consistent to varying degrees with those matrices, 27 lights, source whites, unit-Y linear responses, eight surface ratios and the reference signals. Four anchor lights are removed from the classification benchmark. The eight materials follow the earlier BabelColor ColorChecker Classic order 13–18, 1 and 2. The nominal target surface ratios use the project's KAF-18500 sensitivity model. The M9 target white uses the project's M9 matrices at the supplied stimulus chromaticity and temperature.
- **peers.npz** contains the seven [source response sets](evidence/sources.csv) sampled into synthetic camera matrices and linear surface signals under 45 lights. It excludes A and D65 from the comparison. Ten further lights, including D55, were previously used in neutral-history work and are reported separately. The remaining 33 form the peer evaluation. Each group has a white and 11 coloured signals. The reference uses the M9 matrix model. These are simulated responses, and the palettes differ between the two banks.
- The **balanced** layout uses 270 neutral blocks over three levels and 330 repetitions drawn from eight primary colours or five peer colours. **Variable** uses the earlier seeded layouts with 35%, 6%, 80% and 0% expected neutral shares, unequal patch frequencies, exposure changes and multiplicative scatter. **Alternate** drops the primary yellow patch or switches the peers to the six other surfaces. **Blended** mixes pairs from the alternate palette, using the same linear weights in each camera, a 45% expected neutral share and independent variations in level and phone-channel noise. Seeds are 1216 and 19464. Blended scenes reuse the same simulated lights.
- All 4,160 layout runs keep the scene brightness input at 358 in Q8. The earlier [aggregate file](evidence/prior_scores.csv) also records biased-neutral and brightness checks. The peer and primary sets have different palettes, source models and target approximations. Compare changes within a set. Test counts are related simulations and should not be treated as independent sample sizes.

## Reading the outputs

A block is wrong when its class differs from the virtual reference. Code −1 denotes rejection. Code 0 is an accepted sample outside the named zones. A correction can move a block between two wrong classes, so a changed class need not be a fix. Fewer errors can still give a worse final estimate through area weights and class means.

For positive RGB ratios, define distance as 100 × (exp(max absolute log ratio) − 1). The **decision** columns compare final virtual neutrals. The **cast** columns compare the change of the projected source white relative to the final virtual neutral with the corresponding reference change. The metric expresses a relative channel gap. Counts compare paired scenes. Unselected cases retain their original results.

The **allSkin** group includes eight non-lamp skin samples and three lamp samples. **skin** in the CSV means those eight only. **light** is the webcam card. Entries beginning with **selected** overlap the other groups. Hue is the median CIELAB angle in degrees over sampled tiles. Greys use median b*. Regional tables average the resulting per-frame statistics. The private rendering uses the current colour conversion and Standard sRGB, with optional rotations off. Eligibility, classes, coordinates and inverse are mean contributions over all 24 orders. The inverse includes the resulting colour lookup, unless the column name starts with **fixed**. Comparisons across settings are interventions on the same signal. No absolute skin reference was available.

## Gain-transfer tables

Read [TRANSFER.md](TRANSFER.md) for the test design and decisions. The four first columns of [split_classes.csv](evidence/split_classes.csv) identify the bank, subset, method and scene count. Each balanced scene has 270 greys and 330 colour samples. The named lights and initial majority groups overlap the totals. The initial majority uses the centre probe before the nine-way stability check.

The public [linear table](evidence/return_comparison.csv) reports 50 times the L1 distance between unit-sum RGB vectors. Negative components are clipped at zero. The nonpositive column counts scenes with at least one channel at or below zero before clipping. The [Standard table](evidence/return_lab.csv) uses Euclidean a* and b* distance after 8-bit sRGB rendering. It excludes L* and differs from CIEDE2000. Better and worse count changes beyond 1e-7 against the original in the same group. MaxLoss is the largest increase over the original.

- **native** uses the original balanced projection at the supplied phone neutral. **chart** uses separate simulated six-colour fits at A and D65 for scoring, with weights from the original temperature. Primary scoring uses the two held colours and peer scoring uses five. Their identities can also appear in the estimator's scene. **usual** and **frozen** use the primary renderer with its normal lookup or with the matrix fixed at the as-shot white.
- **all** covers ten layouts per source/model at 0.5× with a 20% neutral. **biased** holds the balanced RAW and reference fixed while altering the supplied R/G and B/G by all four combinations of ±2%. **additional** is kept separate. Balanced Standard results also test 0.25× and 1×.
- In [phone results](evidence/transfer_regions.csv), skin includes all 11 frames. Lamp and other skin are subsets. Shift statistics are paired against the original in the same group. The proxy test uses the green-normalised channel medians of a candidate grey. Its residual is measured on the white selected by the original run of that projection.
- [Skin results](evidence/skin_transfer.csv) reproduce 40 original and 40 reference endpoint records from the gain-order archive, keeping its original exposure convention. The group held3 combines D50, FL11 and LED-RGB1. The omittedAB score averages the 960 reflectances absent from the estimation grid. Hue summaries require chroma of at least five on both sides. Better and worse compare methods within the same input condition. Only estimated runs use no supplied reference white or endpoint.
