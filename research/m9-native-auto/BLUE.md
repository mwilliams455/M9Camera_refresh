# Blue response at fixed M9 white balance

19 December 2026 · [Research index](README.md) · [Firmware packing](ROUND.md) · [White projection](START.md)

**The main cause of the yellow movement is the blue output row. A sensor-derived replacement recovers part of it.** The most consistent phone result came from looking up the blue response using the reported RAW neutral and keeping the final M9 Auto gains fixed. Skin hue moved away from yellow in all 11 regions. The reduction averaged 1.09° of the 2.44° shift associated with dropping the historical correction H. The difference to H measures a change in appearance. There is no matched physical M9 portrait here to tell us the correct hue.

Keep H in production pending calibration evidence. The diagnostic candidate omits it entirely. No renderer, firmware, APK, selector, colour space or device default changed.

## Isolation on the original phone files

We rechecked the 16 DNGs and the tile means used in [the packing study](ROUND.md#original-dngs). The 11 skin regions include three lamp samples, six other views and two window-light shots. Seven lamp greys and one uncertified webcam card patch provide controls. The frames repeat subjects and share one calibration.

The primary trial withholds all blocks touching scored regions and forces the project's no-flash Auto model with the improved projection. Its final neutral f is computed once per frame. Every matrix in a pair receives identical RAW values divided by f, the same exposure, Standard sRGB colour, the translated M9 1.216 curve and paired chroma packing, and the same app RGB inverse. Tungsten Guard, Golden Browns and Oranges are off. A separate control restores the 7° Golden Browns and Oranges settings. These are adjacent Bayer superpixels without full demosaicing, noise processing or JPEG encoding. The archived scene selector can bypass Auto.

### Which channel moved skin?

Swap the three output rows of `(2F + H B) / 3` for those of `(2F + B) / 3` in all six possible orders. F is the [improved four-light fit](CHART.md#what-changed-in-the-test), B the white-balanced Kodak conversion, and H the matrix fitted to the old tungsten review JPEG. Averaging the marginal effects across orders gives the following changes at original exposure. A positive hue step here goes towards yellow.

| Region | Red row | Green row | Blue row | Total |
|---|---:|---:|---:|---:|
| Lamp | +0.58° | −1.20° | +2.88° | +2.26° |
| Other | +0.75° | −1.44° | +3.06° | +2.37° |
| Window | +0.86° | −1.56° | +3.62° | +2.92° |
| All 11, weighted by frames | +0.73° | −1.39° | **+3.11°** | **+2.44°** |

Values use unrounded inputs. Locking the three lamp frames to the sampled grey instead of Auto still gives +2.85° from blue and +2.24° total. The [per-group decomposition](evidence/blue_rows.csv) also shows why the new correction can cancel on some samples. For a balanced row change d, the linear change equals `dR × (R − G) + dB × (B − G)`. In the six other frames, using f to select the blue row gives +1.47% and −1.54% respectively, leaving almost no net change.

### Which white should select the matrix?

| Fixed final white, original exposure | Lamp hue | Other hue | Window hue | Mean step vs H off | Less yellow |
|---|---:|---:|---:|---:|---:|
| H retained | 36.78° | 64.76° | 59.78° | −2.44° | 11/11 |
| H removed | 39.04° | 67.13° | 62.71° | 0° | — |
| New blue row selected at f | 37.60° | 67.28° | 61.16° | −0.59° | 5/11 |
| Selected at the estimated scene neutral | 37.65° | 66.47° | 61.17° | −1.02° | 10/11 |
| Selected at the reported RAW neutral | **37.41°** | **66.47°** | **61.17°** | **−1.09°** | **11/11** |
| Rebuild all channels, reported blue lookup | 37.72° | 67.07° | 62.19° | −0.49° | 7/11 |

`lookupReported` is the blue-only test. The phone neutral only chooses the response weights. It never replaces f. The new row raised mean linear blue by 0.625% relative to H off, leaving red and green exactly unchanged. Skin b* averaged +20.47 without H, +19.90 with this correction and +19.09 with H. The individual hue changes ranged from −2.83° to −0.31°. At −1, 0 and +1 EV the means were −1.05°, −1.09° and −1.18°. All 11 moved in the same direction at each exposure, including with the warm rotations enabled.

The seven candidate greys changed from b* +0.619 to +0.560. The card went from **+9.33 to +9.97**. Preserving an exactly balanced grey cannot guarantee that a physical patch is neutral at f. Constraining the change to vanish at the estimated scene white as well (`twoSource`) made lamp skin yellower by 3.49°. Replacing the absolute blue row came closer to reproducing H on average, but it overcorrected window skin and materially hurt the other sensor models.

[Original-file test](blue_raw.py) · [Raw measurements](evidence/blue_raw.csv) · [12,241,280 paired samples including repeated treatments](evidence/blue_rawcheck.csv)

## What the candidate uses

The input is the active sensor's effective A/D65 calibration, assembled from ColorMatrix, CameraCalibration and AnalogBalance once. Android documents the [XYZ-to-reference-sensor direction](https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#SENSOR_COLOR_TRANSFORM1). These are three-channel transforms. The wavelength curves below are estimates whose accuracy depends on the assumptions.

1. Predict the sensor response to a flat white and 39 Gaussian spectra from 360 to 740 nm, with a 40 nm standard deviation. Use the common observer and standard A and D65 lights. Fit three nonnegative sensitivity curves simultaneously with the relative A level. Weight the white by 12 and penalise second differences, endpoints and magnitude.
2. Repeat with smoothness penalties 0.15 and 0.60 and average the predicted matrices. The choices were exploratory after testing several widths, penalties and bases on the initial models. Keep them fixed on the extra set.
3. Predict balanced colours for the inferred phone and the shared nominal KAF-18500 reference under A, D65, LED-B1 and LED-B5. Fit neutral-preserving matrices using eight common reflectance spectra, then interpolate by inverse squared distance in log R/G and B/G. These are the same eight public patch spectra used by F. **There is no historical JPEG correction in this computation.** A control using only generic Gaussian spectra in place of the eight reflectances performed poorly. This method still relies on a shared target model and reflectance assumptions.
4. Let J be the H-free conversion, T the interpolated estimate, and the subscripts identify output rows. Use `R′ = J_R`, `G′ = J_G` and **`B′ = J_G + T_B − T_G`**. This keeps the existing red and green response and uses the predicted difference between blue and green. The row sums remain one. No per-pixel division, skin classification, brand check, calibration history, Adobe profile or fixed blue boost is used.

The `relative` and `lookupReported` tests retain the earlier red and green rows. Those contain F, which assumed a nominal sensor for the main calibration and used simulated paired data for the peers. The `native` control replaces F with T throughout, retains the balanced B path and sets the same blue difference. `nativeReported` does that while using the reported neutral for the blue difference. This is the stronger test of independence from earlier sensor fits. The full rebuild is weaker on the phone.

[Calibration and blue-row implementation](blue_native.py) · [Shared inputs and separate validation set](blue_inputs.py)


## Does it transfer?

Scores are mean distances in the CIELAB a*, b* plane at 0.5× exposure. Lower is closer to the nominal Kodak target. These are simulations. We have five plausible response curves for one main calibration and seven published sensor response sets with synthetic calibration matrices. The latter lack the phones' actual ForwardMatrix values, so their B path uses the inverse effective colour matrix. The reference and the new conversion share the same nominal KAF model.

### Exact neutral on both sides

The 23-light comparison uses 960 held-out skin spectra and ten other colours. Both sides have the correct neutral and no Auto shift. All variants have zero grey error. The four fit lights are excluded.

| Conversion | Main skin | Main colours | Other skin | Other colours |
|---|---:|---:|---:|---:|
| H retained | 1.62 | 4.65 | 1.98 | 3.26 |
| H removed | 2.25 | 3.99 | 1.70 | 2.52 |
| Replace absolute blue | 1.61 | 4.35 | 1.98 | 3.31 |
| Replace blue relative to green | **1.67** | **3.68** | **1.48** | **2.45** |
| Rebuild all channels from native inputs | 1.69 | 3.86 | 1.48 | 2.59 |
| Use generic spectra for the blue fit | 3.49 | 3.53 | 3.08 | 3.76 |

For the primary model, the relative version reduced mean skin b* error from +1.45 to +0.58 and average signed B/G error from −1.56% to −0.62%. For the peers, b* changed from +0.17 to +0.10 and B/G from −0.16% to −0.09%. Skin improved over the H-free baseline in 107/115 and 126/161 cases respectively. Across the seven models the mean skin error improved for all seven and the colour score improved for six. Applying the very same M9 Auto gains to both sides gave similar skin results, 2.25 → 1.67 and 1.69 → 1.48.

A diagnostic gives the candidate the reference blue for each individual spectrum. Main skin error falls to 1.62 and peer error to 0.97. Supplying the true B/G ratio while retaining the estimated green lowers those to 1.17 and 0.84. These controls require information absent from a phone. The practical `ratioFit` approximation achieved 1.77 and 1.49.

### Separate validation with 3,194 further spectra

The remaining unique skin spectra in the same workbook were excluded from the initial screen by the earlier hash partition. These are spectra, with no claim that they represent different people. We used ten blackbody spectra between 2350 and 4250 K and eight mixed spectra. The mixtures use 20%, 40%, 60% and 80% contributions from either D65 with 2700 K or FL11 with LED-V2, at equal normalised luminance. The 24 colour controls are synthetic peaks and rising and falling edges, so their absolute scores are specific to this set.

| Conversion | Main skin | Main colours | Other skin | Other colours |
|---|---:|---:|---:|---:|
| H retained | 1.35 | 4.79 | 2.06 | 4.92 |
| H removed | 2.36 | 4.57 | 1.18 | 3.70 |
| Replace blue relative to green | 1.50 | 4.20 | 1.26 | 3.77 |
| Rebuild all channels from native inputs | 1.45 | 4.27 | 1.33 | 3.85 |

The warm-light split is the main caution. Main skin error went from 2.27 to 1.42, improving in 49/50 cases. Peer error went from 1.01 to 1.23, improving in only 24/70 cases. On mixtures both groups improved on average. A negative control used the mean response from the other seven calibrations. This increased the 23-light peer error from 1.48 to 1.72 but beat the correctly selected primary response on the extra skin set, 1.26 versus 1.50. The data support a partial correction under specific conditions. They do not establish unique recovery of the real blue sensitivity from the metadata.

### Freeze the final Auto decision, change only the lookup

With an exact reported neutral on the synthetic scenes, `lookupSource` and `lookupReported` coincide. Under the main Auto reference the blue-only replacement changed primary skin error from 5.63 to 5.82 and peer error from 4.18 to 4.00. The Auto baseline already leans blue on the main model. Changing the reference starting white to the digitised sensor white changes those comparisons to 5.92 → 5.68 and 5.66 → 5.53. The [Auto ambiguity](ROUND.md#why-the-simulated-winner-changes) remains.

We also varied only the neutral selecting the blue response, holding white division at the true neutral. The earlier ±0.15 opposing log shifts and ±0.05 common log shifts produced primary skin scores from 1.62 to 1.92, and peer scores from 1.47 to 1.57. The phone neutral can still bias the response even when white balance itself is locked.

[Model code](blue_virtual.py) · [Full controls](evidence/blue_virtual.csv) · [Per-model results](evidence/blue_models.csv)

## Decision and reproduction

Test `lookupReported` alongside `off` and H in diagnostics. Keep the final white, curve, exposure and selector decision identical. A convincing physical check needs a measured neutral beside skin and non-skin colours under the same warm source, using a real M9 and at least two different phone calibrations. The unresolved question is whether the extra blue is accurate under that source. Copying the hue of the old chart would assume the answer.

From `research/m9-native-auto`, run `python check_blue.py` with Python 3.10+ and NumPy. It checks the 830 evidence rows, prior firmware baselines, weighted means, row contributions and 100 matrix trials. For numerical replay use the existing [firmware and private inputs](ROUND.md#reproduce), including SciPy and openpyxl. Use the same variables and prepare the local replay as documented there.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python blue_virtual.py --firmware "$FW" --gain-archive "$GAIN" --spectra "$SPECTRA"
python blue_raw.py --replay "$REPLAY" --firmware "$FW" --archive "$AUTO" --skin-archive "$SKIN" --spectra "$SPECTRA" --raw /path/to/dngs
```

By default the scripts compare against saved CSVs. Use `--write /separate/directory` for new results. Private RAWs, masks, logs, firmware and external spectral datasets remain outside the repository.
