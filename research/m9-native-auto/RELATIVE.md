# Can native calibration recover the M9’s relative white balance?

19 December 2026 · [Research index](README.md) · [Previous chart experiment](CHART.md)

**Partly. Keep the remaining chart correction provisionally.** The starting white can account for substantial yellow in a neutral area. Removing the correction also moves skin towards yellow after the grey is balanced. That independent movement matters, although there is no paired M9 photograph here to tell us which skin hue is closer.

This is an offline test. The app, selector, Tungsten Guard, saturation and colour space are unchanged. All headline results use Standard sRGB, Tungsten Guard off, and both optional warm hue adjustments off. No Adobe profile, device identifier or fixed warmth offset enters the estimator.

## Did Sunlight cause the lamp result?

I matched all seven original lamp DNGs by digest to the archived samples. Each capture log reported `captureResult.awbMode = 1`. [Android defines 1 as Auto and 5 as Daylight](https://developer.android.com/reference/android/hardware/camera2/CameraMetadata#CONTROL_AWB_MODE_AUTO). The capture neutral, DNG AsShotNeutral and renderer input neutral agree exactly in all seven. This rules out a fixed Android Daylight selection for those frames. The phone could still supply a biased Auto neutral, and the app can adjust it. [Local check](relative_logs.py)

The median reported R/G was 11.51% below the ratios of the candidate greys and B/G was 19.90% above. These surfaces are unverified. They give a useful control without establishing the true room white.

We applied each choice to the same archived linear RAW samples at fixed exposure using the improved conversion. Each cell shows **correction retained → removed**. Higher CIELAB b* means more yellow. For the skin samples in this range, increasing hue means moving from red towards yellow. These are averages of per-frame measurements. Absolute errors against a real M9 remain unknown.

| White balance in the replay | Seven candidate greys, b* | Three lamp skin regions, hue |
|---|---:|---:|
| As captured | +14.21 → +15.03 | 52.77° → 54.59° |
| Archived 4.63 selector | +14.02 → +14.88 | 50.24° → 52.21° |
| Candidate grey from the same frame | +0.13 → +0.10 | 42.56° → 44.83° |
| Original M9 estimator, native only | +16.91 → +17.78 | 62.47° → 64.14° |
| New estimate, native only | +16.78 → +17.57 | 62.59° → 64.24° |
| Original M9 estimator with history | +1.87 → +1.93 | 42.10° → 44.48° |
| New estimate with history | +2.42 → +2.52 | 44.39° → 46.42° |

The 4.63 selector gave the firmware estimator zero weight on the 20 archived grids. The last four rows force the no-flash estimator. The history rows use the existing correction reconstructed from 24 earlier neutrals. They show much larger movement than the change of estimator alone. This history is additional information and may include effects of the user's lighting. The grey control uses the same region for setting and scoring white. With that white fixed, removing H moved skin towards yellow in **all three frames, by 2.26° on average**. The hand and forearm samples and the single uncertified webcam card cannot validate skin fidelity.

### Deliberately wrong preset

Using the app's [Sunlight and Tungsten coordinates](../../patches/whitebalance415/README.md) with no learned tint gave +50.84 and +9.99 grey b* respectively, with the correction retained. Sunlight was yellower in every pair by at least 34.82. Tungsten also gave a strong green cast (a* −20.03). The manual test maps xy through the native matrices. Reconstructing the [learned tint](../../patches/phonetint422/README.md) from the same 24 observations gave +30.77 and −30.91 b*, overshooting towards blue on Tungsten. The actual manual tint state at capture is unknown. Both tests are counterfactual.

A separate simulation under illuminant A gave mean main-camera skin error 39.76 with fixed Sunlight, 11.43 starting from Sunlight and letting the original Auto estimator run, and 2.66 starting Auto at the true neutral. Fixed Tungsten gave 6.15. Illuminant A was a fit light. This is a sensitivity check only.

[Phone measurements](evidence/relative_phone.csv) · [Preset and history code](relative_white.py) · [Replay](relative_phone.py) · [Perturbed starting whites](evidence/relative_bias.csv)

## What relative change can we recover?

Use each physical stream's two A/D65 ColorMatrix values, CameraCalibration and AnalogBalance, plus its reported neutral and RAW blocks. In the [native projection](native_cal.py), P maps phone RGB to virtual M9 RGB at the solved temperature. Write `unit` for division by green. For native phone neutral n, starting white w and final estimator white t, the requested gain is

```
w = unit(P n)
g = w / t
phone final white = unit(inverse(P) (w / g))
```

The ratios operate channel by channel. The original route exactly recovers t because w cancels. Expressing the same decision as a relative change cannot repair a bad input by itself. The simulated reference uses the virtual body's own starting white and final limited decision. Neither is shown to the candidate.

[The experiment](relative_white.py) crosses the original and two-reference starting whites with three balanced colour responses. The third uses the project's shared [Kodak model](../../patches/datasheetcolour416/README.md). It keeps the reference white fixed while changing how coloured surfaces reach the estimator. All predicted gains use the same inverse for comparison.

The candidate called `kodakSweep` uses the original starting white and Kodak response. Apply all nine pairs of −0.02, 0 and +0.02 log offsets to red and blue of both the starting white and the 600 blocks. Re-run the [project no-flash estimator](estimator.py), including its limit, and take the geometric mean of the nine gains. This extra averaging is an experiment to reduce sensitivity to classification boundaries. The firmware supplies the decision logic, without the nine-way averaging.

### A limit on exact recovery

[Two simulated lights](evidence/same_white.csv) produce identical calibrated grey grids and reported phone neutrals. One is LED-V2, the other a mixture of D55, D75, FL9 and A. The virtual M9 requires R/G and B/G gains of (1.04320, 0.94009) and (0.98551, 1.02131). Both directions reverse. Even the best common answer must miss at least one case by 4.23% in the worst channel, from half the maximum log separation. This counterexample in the model applies to this pair alone.

## Cross-sensor results

The primary group comprises five plausible spectral responses for one main-camera calibration. The other group uses seven published Samsung and iPhone response models with simulated native matrices. No other physical handsets were measured. The four fit lights A, D65, LED-B1 and LED-B5 were excluded from the 23-light averages. The clean simulation supplies the true neutral as the starting point. Each gain error is `100 × (exp(max(abs(log(predicted / reference)))) − 1)`, averaged over cases.

| Input | Cases | Original | New estimate | Leave starting white alone |
|---|---:|---:|---:|---:|
| Main calibration, 23 lights | 115 | 10.59% | 9.46% | 7.28% |
| Seven other models, 23 lights | 161 | 9.55% | 8.54% | 7.28% |
| Earlier palette, seven models, 33 lights and ten layouts | 2,310 | 8.71% | 9.19% | 12.08% |

The perfect start flatters the unchanged-white control. The earlier palette includes mixed lights and layouts with few or no neutrals. It also changes the reference colour model and surfaces. The new estimate improved 920 cases and worsened 1,111 there. The original colour response with the same averaging gave 8.55% there but 10.84% on the main calibration. There is no consistent winner.

[Gain tables](evidence/relative_gain.csv) · [Earlier layouts](evidence/relative_palette.csv) · [Public replay](relative_palette.py)

### Does better white balance replace the chart correction?

With each white decision fixed, compare `(2F + H B) / 3` to `(2F + B) / 3`. B is the white-normalised Kodak conversion, H the [historical correction](CHART.md#what-changed-in-the-test), and F the four-light fit. H plays no role in calculating the white. Both sides preserve equal RGB channels. Coloured surfaces can still move even when a grey remains neutral.

Results are mean distances in the CIELAB a*, b* plane after the 8-bit Standard sRGB render at 0.5× exposure. Lower is closer to the simulated M9. The 960 test skin spectra are separate from the 180 seen by Auto. The ten colour samples (chart patches 3–12) appear in the mixed scene and are excluded from the fit. The grey has 20% reflectance. The main reference pairs M9 matrix white with digitised KAF-18500 colour. The fit and scoring share this target.

| Group and measure | Original Auto, H retained | New estimate, H retained | New estimate, H removed |
|---|---:|---:|---:|
| Main skin | 8.64 | 8.00 | 8.31 |
| Main colours | 8.53 | 7.87 | 7.47 |
| Main grey | 8.22 | 7.55 | 7.65 |
| Other skin | 7.25 | 6.75 | 6.84 |
| Other colours | 6.54 | 6.15 | 5.72 |
| Other grey | 6.56 | 5.94 | 6.08 |

Removing H helped skin in 97 of 161 cases on the other models. The losses were larger and increased the mean on four of seven models. Under FL6 all seven worsened, from 28.27 to 30.99 on average. Mean colour error improved on all seven.

The improved fit above shares a central fit across primary variants and uses each model's simulated response for the other fits. For a portable alternative, `nativeFit` predicts chart responses from each sensor's two native matrices and a shared target. The main camera retains its native baseline conversion. The other models lack vendor ForwardMatrices and use a matrix inverse proxy. With the new estimate, removing H changed main skin **8.12 → 8.26** and other skin **6.77 → 6.74**. Colours improved **9.57 → 8.90** and **6.24 → 5.70**, respectively. This tiny skin difference on the other models cannot settle the decision.

Changing only the simulated reference to M9 matrix colour reverses the improved-fit skin result. Removal then helps main skin (7.81 → 7.33) and other skin (7.69 → 7.26). A real M9 reference would distinguish these predictions. There is no evidence that H is itself a firmware requirement.

[Scores](evidence/relative_scores.csv) · [Per sensor and light](evidence/relative_detail.csv) · [Reference sensitivity](evidence/relative_target.csv) · [Test code](relative_test.py)

### Separate the gain from the conversion

The [placement test](relative_target.py) also holds conversion at the initial neutral and applies the gain afterwards in linear virtual-sensor RGB. It reproduces the [earlier controls](CHART.md#which-part-of-white-balance-matters). The last two rows use the exact simulated relative gain, information unavailable to a handset.

| Gain and placement | Main skin, H retained → removed | Other skin, H retained → removed |
|---|---:|---:|
| Estimated, through the inverse | 8.00 → 8.31 | 6.75 → 6.84 |
| Estimated, after conversion | 8.47 → 8.56 | 7.92 → 7.72 |
| Exact, through the inverse | 1.93 → 2.21 | 2.61 → 1.96 |
| Exact, after conversion | 1.62 → 2.25 | 1.97 → 1.69 |

Even **perfect** recovery leaves the main calibration worse on skin when H is removed, while the other models improve. With estimated gains, moving the operation after conversion gives higher skin error than the current inverse on both groups. The residual includes a colour-response difference that perfect white balance cannot fix in this model.

## What if the phone starts in the wrong place?

The [bias experiment](relative_bias.py) keeps the actual RAW and reference unchanged. A reported log shift of −0.15 R/G and +0.15 B/G approximates the direction of the lamp discrepancy. The other tests reverse that shift and change both channels together by ±0.05. With a biased starting point, requested gain, gain on the true projected neutral and realised gain through the output conversion can differ.

- Under the lamp-like bias, main skin error was 9.95 with original Auto, 9.18 with the new estimate, and 9.79 after removing H. The other models gave 7.37, 6.36 and 6.70. With the opposite bias the other models lost ground from 6.94 to 7.29 before removal.
- Halving the single Kodak estimate in log space improved the other models' clean skin score from 6.80 to 5.86. With the lamp-like bias it worsened 6.45 to 7.03. On the real phone replay with history, it raised grey b* from +2.30 to +8.05.
- A separate [neutral search](relative_anchor.py) sought at least 60 usable blocks in a ±0.03 log-ratio cluster, within ±0.25 of the reported neutral, spanning at least 2× brightness. It accepted two of 231 grey-free scenes with clean starting whites and **120 of 231** with the lamp-like bias. Every such accepted estimate missed by more than 5%. It accepted none of the seven lamp grids.

[Starting-white results](evidence/relative_bias.csv) · [Neutral detections](evidence/relative_support.csv) · [Simulated adjustments](evidence/relative_anchor.csv) · [Phone adjustments](evidence/relative_anchor_phone.csv)

## Next physical comparison

Measure a neutral alongside skin and orange, green and cyan surfaces under daylight, tungsten and one narrow-band or fluorescent light. Pair custom measured white and Auto on a physical M9 with the same framing, exposure and light, retaining DNGs and Standard sRGB JPEGs. On two phone sensors record RAW, reported neutral, selector weight, estimator decision and final applied white. Compare the green-normalised measured-white to Auto ratios first. Then lock white for the H comparison. Keep the existing default until those measurements distinguish the two target models.

## Reproduce

Start in `research/m9-native-auto` with Python 3.10+ and NumPy. The public checks use the repository and aggregate tables alone. The first cross-checks 1,768 rows, including prior results and the ambiguous grey case. The next two independently replay the older layouts and the neutral search.

```shell
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python check_relative.py
python relative_palette.py
python relative_anchor.py
```

For full replay, use the owner's [local archives](private-archives.sha256), the [same numeric inputs](ISOLATION.md#numeric-inputs-for-the-common-comparison), openpyxl and the existing 1.216 image for the Standard matrices and curve. The first command after setup is optional and checks the seven original DNG and JSON pairs. The other scripts verify the published CSVs. Add `--write /separate/directory` to a numerical replay to regenerate its tables.

```shell
AUTO=/path/to/M9_Native_Auto_Tests
GAIN=/path/to/M9_Gain_Order_Tests
FW=/path/to/m9-1_216.decrypted.upd
SPECTRA=/path/to/numeric-inputs
python relative_logs.py --archive "$AUTO" --lamp-zip /path/to/original-lamp.zip
python relative_phone.py --archive "$AUTO" --firmware "$FW"
for test in relative_test.py relative_target.py relative_bias.py
do
  python "$test" --gain-archive "$GAIN" --firmware "$FW" --spectra "$SPECTRA"
done
python relative_anchor.py --gain-archive "$GAIN" --archive "$AUTO" --firmware "$FW" --spectra "$SPECTRA"
```

The tests preserve the original multiplication order for the initial projection. A half-count rounding boundary in a repeated simulated grey otherwise moved 90 FL1 blocks by a count on one model. The original and colour-only routes now reproduce the prior chart results to the original tolerance. Phone results score preselected linear samples and omit spatial processing and JPEG encoding. The secondary phone rows at 3.5° also enable Oranges. The repository contains no private image data or firmware from this test.
