# Why the blue response overshoots under tungsten

19 December 2026 · [Research index](README.md) · [Previous blue trial](BLUE.md) · [Starting white](START.md)

**The four-light model blended in too much warm LED response under simulated tungsten.** Reconstructing a continuous lamp response from both native colour matrices and the current RAW white reduced the excess blue across seven comparison models. The effect depends on how red contributes to the blue output. It can reverse direction between calibrations.

**Keep this as an offline candidate.** The cautious rule made no additional change to any of the 16 real captures. Light sources with the same sensor white can require different corrections. Production still has the historical chart term H. No app build, selector, white balance gain, saturation, colour space or Tungsten Guard setting changed.

## The controlled comparison

All scores below use the project's Standard sRGB rendering of the nominal KAF-18500 target, with M9 1.216 colour and the [verified chroma arithmetic](ROUND.md). The simulations fix the true neutral for both sides, hold exposure at 0.5× unless stated, and disable extra warm rotations and Tungsten Guard. Error is the mean distance in the CIELAB a*, b* plane. Lower is better. A negative signed b* error means too blue. The target is a model. We have no matched physical M9 portraits.

The seven peers have published sensor responses with simulated calibration pairs. The five main-camera variants are plausible responses for **one** actual calibration. They are not five devices. The [earlier inputs](BLUE.md#does-it-transfer) include 3,194 skin reflectances and 24 synthetic colour controls in the warm sweep. The second temperature grid reuses the other partition of 960 skin reflectances and ten colours. Counts are model and light combinations. Repeated spectra, sensors and lights make these observations dependent.

### What caused it?

Hold red and green rows fixed in the earlier conversion without H. Replace only the difference between blue and green. These 21 cases cover seven peers at 2350, 2500 and 2700 K. All use the same eight public training reflectances, separate from the scored samples.

| Blue response | Skin error | Signed b* | Other colours |
|---|---:|---:|---:|
| No H, before blue replacement | 0.93 | −0.34 | 4.09 |
| Previous four-light estimate | 1.65 | −1.49 | 5.13 |
| Omit LED-B1 and renormalise | 1.18 | −0.83 | 4.48 |
| Use only illuminant A for the final response | 1.15 | −0.79 | 4.39 |
| Supply the actual sensor curves, keep four lights | 1.20 | −0.86 | 5.32 |
| Supply the actual lamp, keep estimated sensor curves | 0.92 | −0.38 | 3.94 |
| Supply both to the eight-sample fit | 0.89 | +0.15 | 4.16 |
| Estimate the continuous lamp from the frame | **0.92** | **−0.37** | **3.94** |

At 2700 K the inverse-square distance in log R/G and B/G assigned **60–69% to LED-B1** on the peers and about 75% on the main calibration. A white close to that LED anchor does not imply a similar spectrum. Even A alone missed some of the response below its 2856 K reference. The known-sensor and known-lamp comparisons show contributions from both errors. Their effects interact. Even with both supplied, an eight-sample linear fit has residual error on unseen surfaces.

For a balanced change in the blue row, linear blue changes by `dR × (R − G) + dB × (B − G)`. At 2700 K the two terms averaged **−0.950 and −0.029 percentage points** of reference blue on the peers, versus **+0.239 and +0.087** on the five main variants. The R−G term accounts for 97% of the mean peer change. The output red and green pixels are identical. Over all three temperatures, changing just the R−G coefficient and its balancing green contribution lowered peer skin error to 0.97. Changing only the B−G coefficient reached 1.52. A single blue gain would miss the change of sign.

[Factor tests](evidence/warm_causes.csv) · [Per-light weights and terms](evidence/warm_lamps.csv) · [Row and calibration controls](evidence/warm_controls.csv)

## Using the two matrices

1. Bind each active stream's A and D65 ColorMatrix values with CameraCalibration and AnalogBalance once. Infer two smooth nonnegative response estimates with the [previous solver](blue_native.py). It uses a common observer, two standard illuminants and penalties of 0.15 and 0.60. The matrices constrain the responses without uniquely determining them.
2. Predict log R/G and B/G for blackbody spectra sampled at 100 through 550 reciprocal megakelvin. Average the two paths. Project the frame neutral onto the nearest segment. The result selects a response only. Pixel white balance stays fixed.
3. Refit the balanced transform T to the shared nominal sensor under this predicted light. Blend into the previous four-light T with smooth transitions. Give full weight from 2200 to 2856 K within 0.01 log distance, fading to zero by 2000 K, 3250 K or 0.03 distance. These are experimental choices made after examining the original sweep. The fallback is the previous H-free method.
4. In the isolated test (`auto`), keep the existing R and G and set B to G plus the estimated T blue-minus-green row. Those fixed rows include the old sensor fit F, which used privileged paired data for peers. The stronger test (`strict`) removes F and the phone ForwardMatrix. Calculate a balanced base from the target matrix times the inverse native matrix at the locked white. Use two thirds T and one third base for R and G, then set B as above. On real files use the locked final white for R and G and the reported neutral for blue selection.
5. The `limited` variant lets the base influence the blue difference too. Cap its share at one third and bound its displacement by half the distance between the two smooth estimates of the blue-minus-green row. Scale by the lamp weight. This tests sensitivity to smoothness. It has no statistical confidence interpretation. The base share averaged 17.3% on peers and 7.9% on the main variants in the 21 and 15 cases below.

The strict and limited paths use only the effective pair as device calibration, plus the current neutral and locked gain state. Both share a nominal target and eight public reflectances. Neither uses the historical tungsten review JPEG matrix, a previous device fit, saved whites, Adobe profiles, device names or skin detection. The historical H appears only as a benchmark. Deliberately duplicating D65 or A in both slots of the spectral solver raised isolated peer skin errors to 3.89 or 2.17 respectively. This checks binding errors, without establishing an optimal single-matrix alternative.

### Fully rebuilt conversion below 2856 K

| Method | Peer skin | Peer colours | Main skin | Main colours |
|---|---:|---:|---:|---:|
| Existing improved conversion with H | 1.56 | 5.89 | 1.26 | 7.07 |
| Same conversion with H omitted | 0.93 | 4.09 | 2.07 | 6.58 |
| Two matrices, previous lighting model | 1.74 | 5.35 | 1.40 | 5.16 |
| Continuous lamp, strict | 0.93 | 4.25 | **1.03** | 5.13 |
| Continuous lamp, fixed one-third blue share | **0.79** | **3.91** | 1.62 | 5.69 |
| Continuous lamp, limited | 0.84 | 4.07 | 1.13 | **5.11** |

Relative to the previous two-matrix reconstruction, the limited trial improved skin and colours together in all 21 peer cases and 8 of 15 main cases. It improved main skin in 13 of 15. Against simply removing H, it won on peer skin in only 11 of 21. The fixed one-third share helps the peers more and hurts the main calibration. The limited trial is a compromise. The strict version also helped the peers at −1 EV (1.52 to 0.84) and +1 EV (1.65 to 0.91).

On a second grid at 2200, 2425, 2600 and 2775 K, the limited trial improved peer skin in 27 of 28 cases (1.71 to 0.89) and colours in 28 of 28 (3.33 to 2.33). Main skin improved in 17 of 20 (1.41 to 1.15). The different colour sets make comparisons across grids inappropriate. Over the original ten temperatures including 2950–4250 K, limited peer skin changed from 1.30 to 1.02 and main skin from 1.29 to 1.23. The different candidate strengths were explored on these models. The second grid tests other temperatures, with no claim of independent device validation.

[Exposure and temperature groups](evidence/warm_summary.csv) · [Per-model results](evidence/warm_models.csv) · [Perturbed neutrals](evidence/warm_stress.csv)

## Where the rule fails

On the 23 original non-training lights, the cautious rule fired in 11 of 276 cases. It fired in none of 96 mixed-light cases. The limited trial left overall peer skin nearly unchanged (1.477 to 1.478) but worsened four LED-RGB1 cases. In a separate test we built a different nonnegative spectrum for each sensor with three narrow bands centred at 440, 545 and 630 nm. Its RAW response to white exactly matches that sensor under 2700 K, including brightness. The method therefore chooses the same correction. Peer skin error rose from 2.93 to 3.91 in this test, getting worse on all seven. This is a counterexample to reliable identification from a single neutral, with no claim about frequency in real rooms.

The white used for colour selection also matters even when all pixel gains stay locked. On the original ten-temperature peer sweep, shifting log R/G and B/G by opposite amounts of 0.05 gave skin errors of 1.09 or 0.96 for the isolated new row. Shifting them together by 0.05 in either direction kept the rule inactive. [Other lights](evidence/warm_other.csv) · [Counterexamples under bands](evidence/warm_lamps.csv)

## What happened on the phone

Replayed the original 16 Bayer files from one calibration with scored blocks withheld from the scene estimate and the no-flash Auto decision. The same final white f and exposure apply to every alternative within a frame. There are 11 skin regions, seven candidate lamp greys and one uncertified webcam card. This uses adjacent Bayer superpixels, Standard sRGB and paired chroma packing before JPEG. The separate production selector can bypass this Auto path.

- The reported white missed the estimated blackbody path by 0.282–0.419 in log-ratio distance. Even the eight sampled patches missed by 0.313–0.405. The gate closes at 0.03. The new correction made **zero changes to its matching previous method** on the original files. The isolated and fully rebuilt methods have different baselines.
- The isolated row kept mean lamp skin hue at 37.41°. Forcing the nearest continuous lamp gave 37.78°, a 0.37° move towards yellow. Across all 11 skin samples, means were 56.22° with H, 58.66° dropping H alone, 57.58° with the previous isolated row, and 58.80° with the strict rebuild. The measurements describe movement only. A physical M9 reference is missing.
- At the same R/B, measured R/G and B/G both averaged 0.789 times the model on the seven lamp greys and 0.751 on the card. Treating the entire difference as green scale and using R/B alone activated the response in 96 of 372 original and mixed cases versus 11 for the cautious rule. Original peer skin in the isolated test worsened from 1.48 to 1.62. On the real lamp skin frames, using this shortcut with the scene estimate moved mean hue from 37.65° to 37.68°. The scale could include the light, the surfaces, metadata or sensor calibration. Do not hard-code a multiplier.

[Phone gates](evidence/warm_gates.csv) · [Phone movements](evidence/warm_raw.csv) · [Packing checks](evidence/warm_rawcheck.csv)

## Next test

Trace the common offset before weakening the distance check. On the same physical stream, compare black-subtracted RAW patch ratios, the reported neutral and the ratios implied by capture gains against both native anchors. Check green averaging, black levels, lens shading, channel order and any gain already applied. Keep the same gain basis throughout. Repeat under a verified continuous lamp, a warm LED and daylight with a known neutral beside skin and non-skin colours. A second real calibration and a matched physical M9 reference will distinguish portability from a change in taste. Keep H, omission alone, the isolated row and the full native trial side by side in diagnostics.

## Reproduce

Run from this directory with Python 3.10+ and NumPy. The public test checks 1,839 evidence rows, compares earlier baselines and exercises the same-white construction and row algebra. The numerical replays also need SciPy, openpyxl, the [previous inputs and setup](ROUND.md#reproduce), and the original files for the phone test. No photographs, firmware, identifiers or private input grids are included here.

```sh
python check_warm.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python warm_virtual.py --firmware "$FW" --gain-archive "$GAIN" --spectra "$SPECTRA"
python warm_raw.py --replay "$REPLAY" --firmware "$FW" --archive "$AUTO" --skin-archive "$SKIN" --spectra "$SPECTRA" --raw /path/to/dngs
```

The scripts compare against the saved CSVs by default. Add `--write /separate/directory` to regenerate. CSV columns ending in `Prev` refer to the row's `compare` method. Columns ending in `Off` compare against removing H alone. In `warm_lamps.csv`, the suffix `B` denotes signed skin b* error, while `rg` and `bg` are linear contributions relative to target blue. The K values are model projections.

[Native method](warm_native.py) · [Synthetic trials](warm_virtual.py) · [Phone replay](warm_raw.py) · [Public checks](check_warm.py)
