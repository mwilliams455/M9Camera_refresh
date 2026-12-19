# Flash pairs and calibration for ordinary flash-off photos

19 December 2026 · [Research index](README.md) · [Earlier two-reference search](TWIN.md)

**Keep the everyday shutter flash off.** A separate setup session could estimate constant red and blue divisors per physical RAW stream. Subsequent photographs would use single-frame RAW and the usual M9 no-flash Auto. A single phone LED of unknown colour does not give a reliable absolute reference. A neutral under a separately characterised broad source is the better next test.

This is offline research. The historical chart correction H, optional warmth offsets, Tungsten Guard and Adobe profiles are excluded from the candidate tests. The existing downstream sensor conversion retains its shared reflectance and nominal Kodak model. No calibration has been installed or persisted. Production behaviour and defaults are unchanged.

## What we could verify

We checked 99 unique Bayer payloads from the earlier studies. All lacked a usable EXIF flash-fired tag. The 37 camera results with an explicit flash mode reported off. No verified matched pair was available. Unknown EXIF status cannot prove the flash was off. All flash measurements below are simulated. The separate indoor and window replay uses real phone RAW with simulated calibration errors.

Android distinguishes the [flash state of a capture](https://developer.android.com/reference/android/hardware/camera2/CaptureResult#FLASH_STATE) from its requested mode. A capture can receive partial illumination. [Native colour transforms](https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#SENSOR_COLOR_TRANSFORM1) refer to the camera's specified calibration lights. The archived signatures used A and D65. [AOSP metadata](https://android.googlesource.com/platform/hardware/interfaces/%2B/14ae5a614b47eeba7fef95b12785f549a184c994/camera/metadata/aidl/android/hardware/camera/metadata/CameraMetadataTag.aidl#558) marks flash colour temperature as a system field. There is no measured LED spectral distribution in this archive. A colour temperature alone would still leave spectral uncertainty.

[Archive inventory](evidence/flash_inventory.csv) · [Published example of ambient subtraction in smartphone colour measurement](https://doi.org/10.1371/journal.pone.0230561)

## How a setup pair would work

Use one physical stream, fixed lens mode, exposure, gain and focus. Keep the same diffuse neutral area in both frames. Work on registered, black-subtracted, linear RAW in the same shading and gain basis before white balance. A candidate implementation should verify actual flash status, reject partial or clipped frames and check for movement, light changes and weak differences.

1. Subtract the ambient signal in the on exposure. For matched exposures, F = RAW_on − RAW_off. If the ambient exposure changed by a known linear factor a, use F = RAW_on − a × RAW_off. This only compensates the ambient component.
2. Take robust log ratios of F_R/F_G and F_B/F_G over the known neutral. Estimate the expected ratios from the native matrix pair and an independent emitter reference.
3. Divide each observed ratio by its expected ratio. The two resulting numbers are the red and blue divisors. Green stays at one. The repeat check needs two consistent pairs.
4. Freeze the accepted divisors. For ordinary shots transform the starting white and Auto statistics into that basis, run the reconstructed M9 1.216 no-flash decision including its limit, then return the final white to the original basis once. At fixed white, (RAW / D) / (white / D) equals RAW / white.

This recovers two *constant channel factors*. It does not provide two independent temperature anchors for a light-dependent model. On a coloured object the difference includes the object's reflectance. Even on a neutral, measured flash white is the product of the emitter response and sensor bias. Changing those in opposite directions preserves both observations when the ambient is also unknown. Dividing the two whites cancels the very gain error we want to measure.

[Solver](flash_native.py) · [Synthetic exposures](flash_inputs.py) · [Pair tests](flash_pairs.py)

## How much emitter information is enough?

The simulation uses the same five plausible sensitivity variants for one real calibration and seven comparison sensors with published response curves and simulated matrices. These are 12 models. Each receives nine standard LED spectra as stand-ins, including warm, blue-pump, violet and RGB cases. None is a measured Xiaomi flash. Two pairs use lights A and D50 for ambient, 96 neutral tiles, varying brightness, simulated noise and 12-bit quantisation. The injected test divisors are 0.74 and 0.86. We also ran a clean unity control.

| Information available | Both channels within 3% | Mean error of worse channel |
|---|---:|---:|
| Exact expected neutral RGB for that sensor and LED, upper bound | 108 / 108 | 0.11% |
| Actual LED spectrum and two smooth native sensitivity estimates | 33 / 108 | 4.89% |
| Actual LED XYZ and interpolated native matrix | 11 / 108 | 8.84% |
| Actual correlated colour temperature and assumed blackbody | 8 / 108 | 8.22% |
| Treat every LED as D65 | 2 / 108 | 48.42% |

The first row supplies the true sensor response as a control. It measures the subtraction and sampling error alone. The native estimates use [the prior sensitivity reconstruction](BLUE.md) from A and D65. Restricting the set to LED-B3, B4 and B5 still gave only 11/36 within 3% with the exact spectrum and 2/36 with a D65 assumption. These counts describe the selected stress cases, without weighting for real phone models.

The [fault trials](evidence/flash_faults.csv) considered exposure mismatch, ambient flicker, tint, weak signal, partial illumination, shading, noise and motion. The exploratory filter requires at least 60% usable tiles, a 90th-percentile log-ratio spread up to 0.035, flash green signal at least half the ambient green signal and repeats within 0.02 log units. Weak signal and the simulated 20% motion were rejected. A fixed surface tint or repeating ambient change could pass. Different ambient conditions exposed a 10% exposure error that repeated same-light measurements missed.

We also tried identifying an unknown fixed LED by fitting ambient and flash whites jointly against a light library. With the true LED among nine candidates, one warm pair recovered both factors in 19/108 cases. Repeating the same light gave 19/108. Three distinct broad ambient sources gave 34/108. With unlisted emitter mixtures, three sources gave 10/108. The confidence test accepted 46 of those unlisted cases, 42 of them wrong.

[Emitter results](evidence/flash_spectra.csv) · [Unknown emitter search](flash_unknown.py) · [Joint fit results](evidence/flash_unknown.csv)

## What happens to ordinary flash-off images?

We froze each fit and ran the [43-light holdout](flash_virtual.py) with no flash in the test scenes. All methods used the same virtual M9 white, M9 Auto reference decision, nominal Kodak colour target, exact scene whites and Standard sRGB pipeline as [the previous study](STABLE.md#controlled-transfer-to-other-sensors). The figures are mean distances in the CIELAB a*, b* plane over 960 withheld skin reflectances and ten colours. Lower values are closer to the simulated target.

| Calibration with unequal true factors | Main variants, skin / colour | Comparison models, skin / colour |
|---|---:|---:|
| No basis adjustment | 7.88 / 7.99 | 7.69 / 6.97 |
| LED-B4 pairs, assume D65 | 10.07 / 10.10 | 10.26 / 8.85 |
| LED-B4 pairs, supplied LED spectrum | 6.42 / 6.74 | 6.00 / 5.57 |
| Known D55, flash free | 6.47 / 6.80 | 5.61 / 5.29 |
| True sensor factors | 6.49 / 6.86 | 5.62 / 5.29 |

The D55 row here uses an exact neutral reading. The noisy version is tested below. Estimated factors can occasionally score better than true factors because the projection and colour model have other errors. On the clean control, forcing the LED spectrum fit increased comparison-model skin error from 5.62 to 6.00. Supplying the true factors in the main mixed-light cases increased skin error from 5.05 to 6.68.

### Sensitivity of the original images

We applied only the **simulated residual errors** from five clean main variants to 16 separate original Bayer files. The scored areas were hidden from the estimator. The five variants share the exact effective matrices in the archive. Each result was rendered with the same no-flash Auto, exposure and Standard packing. The ranges show variation across five response assumptions.

| Residual applied to the earlier baseline | Mean absolute b* on 7 lamp greys | Mean hue on 3 lamp skin regions |
|---|---:|---:|
| None | 1.17 | 38.14° |
| LED-B4, supplied spectrum | 1.11–4.13 | 38.01–44.08° |
| LED-B4 treated as D65 | 2.87–3.73 | 31.78–39.35° |
| Known D55 | 1.04–1.13 | 38.48–38.89° |
| D55 treated as D65 | 2.26–2.37 | 33.11–33.53° |

These are possible shifts on the archived photos. There is no physical flash calibration, independently measured ambient spectrum or matched physical M9 skin reference for the phone captures.

[Virtual results](evidence/flash_virtual.csv) · [Phone sensitivity](evidence/flash_raw.csv) · [Packing checks](evidence/flash_packing.csv)

## A flash-free calibration session

With 96 simulated neutral readings and noise, independently identified D55 recovered the red and blue factors within 3% on all 12 models. The mean worse-channel error was 0.51%. Misidentifying D55 as D65 gave 0/12 successes and 9.67% mean error. Around a 6000 K daylight mixture, the ±250 K perturbations passed in 24/24 tests and ±500 K in 0/24. These are reciprocal-temperature interpolation tests. Around a 3200 K blackbody, ±100 K passed in 19/24 and ±250 K in 0/24. There is no universal safe Kelvin tolerance.

After fitting only D55, the predicted neutral under A, a 3200 K blackbody and D65 stayed within 3% on all 12 models. LED-B4 passed on 2/12 and FL11 on 4/12. These last checks include errors in the inferred sensitivity at the new source. A static diagonal does not solve the spectrum-dependent response.

In a separate five-light replay, main-variant skin error under A fell from 4.30 to 1.41 with the D55 fit. Under D65 it rose from 3.66 to 4.21. Even the true divisors scored 4.18 there. Further tests should isolate how the projected white changes Auto and colour conversion at fixed calibration. The controls also show failure when the bias belongs only to the reported white or changes between calibration and capture.

[Ambient tests](evidence/flash_ambient.csv) · [Five-light rendering and controls](evidence/flash_transfer.csv)

### Can several lenses remove the need for a known source?

Taking ratios between lenses measures relative differences. An unknown diagonal shared by every lens cancels. With an independently correct comparison lens and the same neutral under 43 lights, selecting the closest model light from that lens recovered both factors within 3% on 1,460/1,806 directed comparison pairs and 679/1,505 transfers to main variants. Giving the reference the same injected bias produced zero successful recoveries. Assuming a majority of three lenses was correct recovered 2,238/4,515 cases with one biased main sensor and 0/4,515 when all shared the bias.

In 176 archived camera records eight cross-stream pairs were less than 90 seconds apart. The three stream 1 versus 3 estimates varied by 13.55% on the worse channel with nearest-light selection. No verified common surface, light or trusted lens was available. We used none of these comparisons to fit a correction.

[Relative tests](evidence/flash_relative.csv) · [Three-lens tests](evidence/flash_consensus.csv) · [Archive proximity checks](evidence/flash_archive.csv)

## Decision and next measurement

Keep ordinary photography flash off. The phone flash could check repeatability or serve as a transfer source after independent characterisation for that LED mode and sensor. The tests give no reason to require a flash pair during normal shooting or to remove H from production.

The preferred experiment is one neutral measurement per physical RAW stream under a verified broad-spectrum source, repeated at different exposures. Retain the ordinary DNG and matching physical metadata. Freeze the solution and hold out a warm light and an LED. Verify sensor whites and M9 Auto separately. A labelled bulb, unmeasured window or unverified webcam card cannot establish the ground truth by itself. Test against paired physical M9 photographs before making claims about intended warmth.

## Reproduce

[Public checks](check_flash.py) use NumPy and Python 3.10+. Numerical replays use the [previous private folders and spectra](TWIN.md#reproduce). Scripts check stored tables by default. Use `--write /separate/directory` to generate fresh evidence.

```bash
python check_flash.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
logs=(--logs "$LOGS" "$EXTRA" "$PAIRED")
raw=(--raw "$ORIGINALS" "$CARDSET")
python flash_inventory.py "${raw[@]}" "${logs[@]}" --pool "$POOL1" "$POOL2" "$POOL3" "$POOL4"
python flash_archive.py --spectra "$SPECTRA" "${logs[@]}"
for part in ambient pairs relative unknown
do
    python "flash_${part}.py" --spectra "$SPECTRA"
done
for part in virtual transfer
do
    python "flash_${part}.py" --spectra "$SPECTRA" --gain-archive "$GAIN" --firmware "$FW"
done
python flash_raw.py --spectra "$SPECTRA" "${raw[@]}" --archive "$AUTO" --skin-archive "$SKIN" --replay "$REPLAY" --firmware "$FW"
```
