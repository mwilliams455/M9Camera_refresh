# Can the colour transform distinguish a calibration error from the light?

19 December 2026 · [Research index](README.md) · [Origin of the 21% discrepancy](SCALE.md)

**The RAW scene adds useful evidence when it contains varied materials. We still cannot safely assign the discrepancy to calibration in an ordinary portrait.** The capture matrix sometimes favours the same explanation even when the spectrum changes. A stricter rule avoids many false adjustments by leaving most frames alone.

Keep this diagnostic out of production. The experiments use neither the historical tungsten chart correction H nor a stored sensor fit, device name, Adobe profile or previous white measurement. The active phone matrix is evidence about illumination only. The M9 renderer keeps its own colour path. No app code, default, APK, preset, saturation or colour space changed.

## What we measured on the phones

[Android's capture transform](https://developer.android.com/reference/android/hardware/camera2/CaptureResult#COLOR_CORRECTION_TRANSFORM) maps camera colours towards linear sRGB. A device can select this transform using its own white balance decision. The [native ForwardMatrices](https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#SENSOR_FORWARD_MATRIX1) describe white-balanced reference camera colour in XYZ D50. They have different roles from the native XYZ-to-camera ColorMatrices and per-device CameraCalibration used to estimate spectral responses.

We checked 93 distinct capture records, including four additional records with another main-camera calibration. The physical result matched the requested stream. One record used manual matrix mode and was excluded. The remaining 92 reported FAST. All transform row sums were within 1/128 of unity. Grouping uses effective matrix signatures, independent of device branding. The stream names describe this data set only.

| Native calibration | FAST records | Distinct capture matrices | Mean scale from R/B | Mean scale using matrix choice | More than one light candidate |
|---|---:|---:|---:|---:|---:|
| Main | 81 | 50 | 0.763 | 0.786 | 75 |
| Second main | 4 | 4 | 0.855 | 0.871 | 4 |
| Shorter telephoto | 2 | 2 | 1.040 | 1.078 | 1 |
| Longer telephoto | 5 | 4 | 1.000 | 1.024 | 5 |

These are model estimates at the reported neutral. The earlier 0.789 result was measured on seven specific grey regions. The different means cannot establish camera faults or differences in the light between streams.

- Across 3,240 main-camera frame pairs, the five pairs with identical neutrals also had identical matrices. Another 98 pairs with different neutrals shared a matrix. These pair counts reuse frames. They show neither independence nor a unique mapping from the matrix back to a white.
- In **60 of the 75** main-camera records with alternatives, the distance to the closest predicted matrix exceeded the entire span between the predicted matrices. Distance is the Frobenius norm after normalising each row to unit sum. Possible contributors include our estimated spectral response, the set of candidate lights, the assumed adaptation and the phone's rendering choices.
- We also interpolated the native ForwardMatrices in reciprocal temperature, converted XYZ D50 to linear sRGB, and used that as the smooth-light baseline. The per-device calibration was diagonal in these records, so its scale cancels at matched white. Shifting each predicted set to that baseline reduced the median closest distance across 81 records from 0.471 to 0.420. **62 of 75** still exceeded the corresponding span. This diagnostic rejects non-diagonal calibrations.

### Ten paired DNGs

We required matching capture name, dimensions, ISO, exposure, neutral, illuminants and both sets of all three calibration matrices. Two files expanded both black and white levels by 16. Normalisation uses each file's actual levels. One additional DNG lacked an eligible transform in this set. Six main frames used RGGB and four from the other calibration used BGGR. We read the Bayer order and each gain map's declared pixel offsets, including the 50 MP capture.

In each of 40 × 30 blocks we sampled 64 Bayer cells, removed black, applied DNG lens shading and averaged the two green sites. We excluded blocks with any sampled site at or above 98% or any channel mean at or below 0.8% of range before shading. **5,885 blocks** remained. Removing shading left all ten RAW winners unchanged. Dropping one quadrant at a time preserved the winner in all four trials for eight frames.

Nine frames had a choice of lights. RAW and capture matrix selected the same candidate on **4/9**, compared with **3/9** for the interpolated ForwardMatrix alone, **3/9** for always choosing the smooth light and **4/9** after shifting to the native baseline. Only one of five informative frames on the original main camera agreed. The stricter scale rule acted on **0/10**. Agreement alone cannot establish accuracy. These ten captures lack independent light labels.

[Replay](chroma_phone.py) · [Log aggregates](evidence/chroma_logs.csv) · [DNG aggregates](evidence/chroma_dng.csv)

## How the detector works

The [detector](chroma_native.py) builds two smooth sensor sensitivity estimates from that stream's effective A and D65 matrices, as in [the tungsten study](WARM.md). Let g denote the factor multiplying red and blue relative to green. Candidate lights are a blackbody fitted to log(R/B) and members of a fixed 27-light set within 0.08 of that log ratio. Each implies a g from the geometric mean of R/G and B/G divided by its predicted value. When only one candidate survives, apparent agreement is automatic.

1. For each light, predict a white-preserving linear sRGB transform by least squares on smooth synthetic reflectances using the CIE observer and Bradford adaptation. Compare the reported matrix with each prediction.
2. Measure the covariance of log(R/G) and log(B/G) across RAW blocks after subtracting their means. Divide by its trace. A constant gain on any channel moves the centre without changing this shape. Changing the spectrum can alter the shape because materials reflect different wavelengths. Compare with the predicted shapes for the same generic reflectances.
3. The ordinary rule considers deficits below 0.90, requires a RAW RMS radius above 0.06, and accepts scales that agree within 0.04 in log units. It takes their geometric mean. The stricter rule also requires a competing estimate of at least 0.90 and at least 10% above the proposal. Out-of-range cases retain unity. The thresholds are exploratory.
4. Apply the estimate only to the calibration basis. Dividing both the incoming RGB and the white by the same vector (g, 1, g) leaves the balanced signal unchanged. With white fixed, only the colour conversion can move. The [existing H-free conversion](scale_native.py) includes the shared nominal Kodak target and public reference reflectances. No scene materials are identified by the detector.

## What happens when whites match exactly

For each of 12 models, one input is a clean FL4 fluorescent. The other is a continuous lamp with a planted scale error of 0.795–0.832. Both produce the [same RAW white](scale_ambiguity.py). Five models share one main-camera calibration. Seven comparison models use published sensitivities and simulated calibration pairs. These simulations reuse materials and sensor models.

With only these two alternatives, RAW covariance chose correctly in **553/576** varied scenes but **325/576** skin-only scenes. The skin result hides a strong bias. It chose the error in all 288 genuine error cases and recognised only **37/288** clean fluorescent cases.

The simulated camera transform used the true response and light, a separate training palette and rounding to 1/128. Its closest model matched 360/576 decisions per scene type. A transform indexed by the shared white alone matched 288/576. Changing saturation in the simulated matrix by 15% changed the first result to 432/576. These controls measure sensitivity to the reporting assumption. They do not reconstruct the handset's ISP.

### A stronger limit with coloured surfaces

For each model we constructed 26 bounded, smooth reflectances that give identical RGB triples under both conditions. The same materials are used on both sides. We projected a smooth basis onto the null space of the three response differences and kept reflectances between 0.10 and 0.90. All 312 pairs matched to within 10⁻¹⁰, including after the same white-indexed colour matrix. The colour spread had two nonzero dimensions in every model.

The nominal M9 targets still differed, by a mean of 0.92–2.86 a*, b* units depending on model. No deterministic analysis of those identical inputs can always choose correctly. A matrix derived from an independent light measurement could break the tie. The construction demonstrates possibility and says nothing about how often it occurs in a room.

[Paired cases](evidence/chroma_paired.csv) · [Construction](chroma_overlap.py) · [Equal RAW results](evidence/chroma_overlap.csv)

## Does it protect skin and other colours?

A second test changed the reflectance distributions, added synthetic tile noise and required at least 24 usable samples. After seeing the first experiment we added a diversity check. RMS radius must reach 0.15 and the smaller normalised covariance eigenvalue must reach 0.10. The two-way test applies a correction only if the RAW and simulated spectral matrix both select the scale error and the diversity check passes.

| Material mix at nominal exposure | Errors detected out of 384 | Clean fluorescent cases changed out of 384 |
|---|---:|---:|
| Varied smooth reflectances | 374 | 0 |
| Approximately 85% skin | 356 | 98 |
| Only skin | 0 | 0 |
| Almost neutral wall | 0 | 0 |
| Coloured surfaces with peaks concentrated around green | 366 | 278 |

Zeroes on skin and walls mean abstention. High spread alone cannot guarantee varied materials. At one eighth exposure only 21 of 384 clean portrait cases and 41 of 384 error cases passed sample count. Performance on the survivors does not predict general low-light reliability.

[Stress test](chroma_stress.py) · [Outcomes](evidence/chroma_stress.csv)

### Wider lighting test

We then tested 15 other fluorescent spectra, five discharge lamps, five further standard lights, ten blackbodies and eight mixtures. Each model and light had 24 scene draws per material family with exact neutral and fixed exposure. The table covers varied scenes on the seven comparison models, with 7,224 trials per scale condition. This uses the original multi-light rules, separate from the two-way diversity experiment. A detection is a proposed change on g = 0.8, regardless of its magnitude. A false change is any correction at g = 1.

| Decision | Detected | False changes | Skin error on g = 0.8 | Colour error on g = 0.8 |
|---|---:|---:|---:|---:|
| Leave unchanged | 0% | 0% | 1.585 | 2.919 |
| Smooth light from R/B | 100% | 12.29% | 1.386 | 2.519 |
| Simulated spectral matrix | 99.34% | 8.64% | 1.388 | 2.547 |
| RAW statistics | 94.32% | 8.18% | 1.435 | 2.619 |
| Both agree on scale | 63.19% | 7.89% | 1.466 | 2.688 |
| Same rule with white-indexed matrix | 64.24% | 7.96% | 1.457 | 2.690 |
| Stricter scale rule | 13.40% | 0.22% | 1.544 | 2.860 |
| Known true scale | 100% | 0% | 1.372 | 2.521 |

Errors are mean Euclidean distances in the CIELAB a*, b* plane for 960 held-out skin reflectances and ten held-out colours against the nominal KAF-18500 model. The firmware replay uses fixed white, 0.5× exposure and Standard sRGB. The detector sees separate materials. All 570 false changes under ordinary agreement occurred on fluorescent or discharge lamps. On clean inputs, peer skin error rose from 1.372 to 1.390. The white-indexed control gave almost identical results.

The five main variants gave 63.99% detection and 8.37% false changes under ordinary agreement, versus 12.62% and zero under the stricter rule. Even an exact scale does not correct other inaccuracies in the simulated conversion. A wrong factor can accidentally improve an output score.

[Simulation](chroma_virtual.py) · [All groups](evidence/chroma_virtual.csv)

## Original indoor replay

The earlier 16 scored DNGs have no corresponding live matrix in the available capture metadata. We used the RAW vote alone and withheld the scoring regions from the estimator. The 30 × 20 archived grid uses block means, with the same range cutoffs applied to those means. We replayed nearest-white M9 Auto independently of the production low-light selector, with Standard sRGB and optional warm adjustments off.

| Measurement | Unchanged | RAW vote | RAW vote with competing scale required |
|---|---:|---:|---:|
| Seven lamp greys, mean g after adjustment | 0.789 | 0.896 | 0.845 |
| Seven lamp greys, mean b* after Auto | +0.56 | +0.30 | +0.48 |
| Webcam card b* after Auto | +10.01 | +10.20 | +10.01 |
| Lamp skin hue after Auto, three regions | 38.14° | 37.31° | 37.37° |
| Window skin hue after Auto, two regions | 63.55° | 65.19° | 63.55° |

The RAW vote changed five of seven grey cases. At locked white, mean lamp skin hue moved −0.10° and window skin −0.55°. Recomputing Auto changed the net movements to −0.83° and +1.64°. The six other skin regions were unchanged. These are measured movements. There is no paired physical M9 skin reference, and the webcam patch has no certified reference value.

[Indoor replay](chroma_indoor.py) · [All measured regions](evidence/chroma_indoor.csv)

## Next test

Hold a neutral, a face or skin proxy and several coloured materials fixed. Capture a continuous lamp and a fluorescent or LED source with independently measured spectra. Adjust light mixes to get close in sensor R/B, then repeat with most colours covered and with exposure bracketed. Preserve the original DNG and matching physical capture result including neutral, gains, transform, mode, exposure and both calibration sets. Repeat on another stream. Test whether the transform tracks the light when the materials change and whether an inferred scale transfers to the second source without refitting. A paired physical M9 capture would independently test intended skin colour. Keep the phone's matrix out of final rendering.

## Reproduce

From this folder the public check needs Python 3.10+ and NumPy. Numerical replay also uses SciPy, openpyxl, the [previous setup](ROUND.md#reproduce) and [spectral inputs](SCALE.md#reproduce). The owner-only phone replay uses the earlier 89 primary logs plus four paired logs from a second calibration and the ten matching DNGs. Use separate folders if needed. The grid replay uses the original scored DNGs. Inputs, logs, firmware, per-frame data and identifiers remain private.

```sh
python check_chroma.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python chroma_phone.py --spectra "$SPECTRA" --skin-archive "$SKIN" --logs "$LOGS" "$EXTRA" --raw "$MATCHED" "$EXTRA"
python chroma_indoor.py --spectra "$SPECTRA" --skin-archive "$SKIN" --archive "$AUTO" --replay "$REPLAY" --firmware "$FW" --raw "$ORIGINALS"
python chroma_virtual.py --spectra "$SPECTRA" --gain-archive "$GAIN" --firmware "$FW"
python chroma_overlap.py --spectra "$SPECTRA" --gain-archive "$GAIN" --firmware "$FW"
python chroma_stress.py --spectra "$SPECTRA"
```

All numerical replays compare with the saved results by default. Use `--write /separate/directory` to produce fresh tables. [Public checks](check_chroma.py) reconcile 856 rows, earlier baselines and 100 random invariance and equal-response trials.
