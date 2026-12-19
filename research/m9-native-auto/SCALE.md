# Tracing the 21% red and blue discrepancy

19 December 2026 · [Research index](README.md) · [Tungsten model](WARM.md) · [Blue row](BLUE.md)

**The main camera has a persistent discrepancy between its RAW white ratios and the white ratios predicted from its calibration.** The effect is present before M9Cam shading, colour processing and the historical chart correction H. It also appears in the camera's own neutral estimates. We cannot assign the exact split between sensor response, upstream processing, calibration and the light spectrum from those observations alone.

A frame-only estimate brought the seven withheld lamp greys very close to the predicted curve without H. It can also remove genuine lamp colour. Keep it in diagnostics. No production code, app settings or historical correction changed.

## What the percentage measures

The [previous experiment](WARM.md#what-happened-on-the-phone) chose the model temperature by matching the red-to-blue ratio of a candidate neutral. For log ratios r = log(R/G) and b = log(B/G), that matches r − b. The remaining difference in r and b must then be equal. **Their agreement is imposed by the comparison.** It supplies one scale observation, with no independent evidence of a green gain fault.

Define g as the observed geometric mean of R/G and B/G divided by the predicted geometric mean at that R/B. The average g was 0.7885. A 21.15% deficit would require a factor of about 1.268 in the calibration basis if the whole discrepancy came from a constant scale. Applying that directly to white-balanced pixels would introduce a new cast.

## Trace through the phone

Reopened all 20 DNGs by digest. Verified their RGGB layout, levels, active colour matrices, archived neutral ratios and RAW grids. The 16 earlier files use white 1023 and black 64. The four expanded files use 16368 and 1024. All channels share that scale. All 16 available matching legacy logs agreed with the DNG neutral and levels. One duplicate filename was resolved by ISO and exposure time before testing white.

| Seven lamp grey regions | Mean g | Below prediction |
|---|---:|---:|
| Black-subtracted Bayer, no shading | 0.7671 | 23.29% |
| First green site alone | 0.7673 | 23.27% |
| Second green site alone | 0.7682 | 23.18% |
| Nominal black minus one code | 0.7781 | 22.19% |
| Nominal black plus one code | 0.7557 | 24.43% |
| Full DNG lens shading | 0.7822 | 21.78% |
| App shading, rounding and falloff | 0.7885 | 21.15% |
| Same pixels, direct native matrix prediction | 0.7877 | 21.23% |
| Same pixels, omit CameraCalibration in direct prediction | 0.8064 | 19.36% |
| Camera-reported neutral in those frames | 0.8066 | 19.34% |

No sampled grey channel saturated. Green-site median signals differed by at most 0.93%. A common black offset that removed the effect would need to vary from −63.8 to −11.3 codes relative to the documented pedestal. Green-only offsets would have to vary from +8.6 to +47.7. This rules against one wrong black constant. A direct projection with the effective matrices reproduced the result to within 0.1 percentage point on average, independently of the spectral reconstruction used in the earlier model.

[RAW checks](scale_bayer.py) · [File counts](evidence/scale_files.csv) · [Bayer measurements](evidence/scale_bayer.csv)

### A second check using other captures

The [Android calibration contract](https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#SENSOR_COLOR_TRANSFORM1) maps XYZ to the reference sensor, then the per-device calibration maps into native sensor coordinates. A [capture neutral](https://developer.android.com/reference/android/hardware/camera2/CaptureResult#SENSOR_NEUTRAL_COLOR_POINT) is an estimate in that space. The DNGs have no separate analog-balance tag. The effective A and D65 transforms here include the per-device term once.

The 89 additional M9 logs have distinct capture paths and three calibration signatures. The physical result matched the requested camera, and all logged Camera2 neutral values agreed with the sensor descriptors to within 10⁻⁶. Across the 57 logs with reported gains, reciprocal gains normalised to green agreed with the neutral ratios within 0.174%. The two green gains matched. That checks the handoff. Gains and neutral can share an upstream estimate.

| Lens | Logs | Median g | Range | With gains |
|---|---:|---:|---:|---:|
| Main | 82 | 0.759 | 0.660–0.833 | 51 |
| Shorter telephoto | 2 | 1.040 | 1.012–1.067 | 2 |
| Longer telephoto | 5 | 1.011 | 0.912–1.034 | 4 |

Every main-camera observation was below 0.90. None of the telephoto observations were. This is strong evidence to investigate the main stream's mapping. The telephoto samples are sparse, the light is uncontrolled, and the scenes are not matched. The log medians are **never used to correct images**.

[Metadata checks](scale_logs.py) · [Aggregated lens results](evidence/scale_logs.csv)

## Correcting the calibration basis without H

The [single-frame method](scale_native.py) uses the current stream's native matrix pair, the reported neutral and a scene neutral from the [previous RAW block search](START.md). Scored blocks are withheld. The search may fall back to the reported neutral. The colour path is the previous fully rebuilt [limited version](WARM.md#using-the-two-matrices), including its shared nominal Kodak model and public reflectances. No historical JPEG correction, previous sensor fit, Adobe profile, per-device constant or saved calibration history enters a candidate.

- **Full** assumes a continuous lamp and assigns the entire common residual to scale.
- **Minimum** finds which scales can explain the observed neutral with a mixture of model lights. Green-normalised mixtures form a convex region. Intersect it with the observed R/B ray. Choose the value nearest one after allowing 0.02 log tolerance. An unsupported ray leaves the input alone.
- **Guarded** uses a larger light set and requires both the scene and reported whites outside the region on the same side. Ramp the full correction from zero to full strength over 0.02–0.10 log distance beyond the nearer boundary. The thresholds are exploratory.

For D = (g, 1, g), convert both the scene data and lookup whites to the same calibration basis by dividing by D. At a locked final neutral f, (RAW / D) / (f / D) equals RAW / f. We assert this per sample. Only the colour transform changes in that trial. A second trial repeats the project M9 1.216 no-flash Auto decision with the improved nearest-white projection. The direct projection is an additional control. All use Standard sRGB with the optional warm adjustments off.

| Method | Withheld grey g after adjustment | Grey b* after Auto | Lamp skin hue, locked | Lamp skin hue after Auto | Window skin hue after Auto |
|---|---:|---:|---:|---:|---:|
| Unchanged native path | 0.789 | +0.56 | 38.14° | 38.14° | 63.55° |
| Minimum | 0.827 | +0.49 | 38.08° | 38.25° | 65.08° |
| Guarded | 0.811 | +0.49 | 38.11° | 38.37° | 65.68° |
| Full | **0.992** | **+0.09** | 37.99° | 37.29° | 65.68° |

Full scale from the unscored scene averaged 0.795. Using the phone report alone gave 0.807 and brought the greys to 0.978. The direct projection's grey b* fell from +15.59 to +0.12 with full correction. The improved projection already handled much of that error. The isolated colour response moved the three lamp skin samples by only −0.16° on average. Allowing Auto to change moved them −0.85°, while the two window samples moved +2.13°.

The uncertified LC02 patch reached g = 0.994 with full correction but remained yellow after Auto, b* +10.26 versus +10.01 before. Matching the model's scale does not settle the final warmth. The [previous limit test](START.md#where-did-the-yellow-originate) found a separate source of card warmth. These hue changes describe movement only. There is no paired physical M9 skin reference.

[Phone replay](scale_raw.py) · [Withheld scale](evidence/scale_withheld.csv) · [Rendered regions](evidence/scale_raw.csv) · [Packing checks](evidence/scale_rawcheck.csv)
## What a single white cannot resolve

For each simulated sensor we made two scenes with the same calibration and exactly the same white, including brightness. One scene used fluorescent illuminant FL4 with correct calibration. The other used a blackbody matched in R/B, with red and blue scaled relative to green by 0.795–0.832 across all 12 models. The equality held within 10⁻¹¹. Any rule that sees just the two matrices and that neutral must make the same choice.

| Seven comparison models | Skin before | Skin after full correction | Colours before | Colours after |
|---|---:|---:|---:|---:|
| Blackbody with a real scale error | 1.95 | 0.82 | 3.69 | 2.21 |
| Fluorescent with no scale error | 0.83 | 1.78 | 1.78 | 2.76 |

The exact counterexample applies to a neutral alone. Other scene data or a measured source can add information. It does not establish that FL4 was present in the room.

[Construction](scale_ambiguity.py) · [Results](evidence/scale_ambiguity.csv)

### Cross-sensor tests

Scores above and below are mean distances in CIELAB a*, b* at 0.5× exposure against the nominal KAF-18500 model. Lower is better. The seven peer models use published responses with simulated calibration pairs. The five main variants share one real calibration. The physical logs and the simulated models are separate tests.

1. The initial envelope used 12 standard lights and a blackbody grid with both smooth response estimates. Test 15 other standard lights, ten blackbodies and eight mixtures from the previous study. With a true factor of 0.8, mean peer skin error fell from 1.54 to 1.41 under full adjustment and 1.49 under minimum adjustment. On clean inputs minimum still changed 20 of 231 cases, all fluorescent.
2. Expand the envelope to the earlier 27 standard lights and the blackbody grid. Challenge it with 15 FL3-series fluorescents, five HP discharge lamps and B, C, E, ID50 and ID65. With a true 0.8 factor the guarded route improved peer skin from 1.64 to 1.57. On clean inputs it changed 24 of 175 cases, worsening 13. The synthetic tests give it the exact observed neutral for both estimates. The tests cover factors 0.8, 1 and 1.25. Percent scale error measures the estimated factor divided by the true factor, so doing nothing on a true 0.8 factor scores 25%.
3. **Positive control.** Supply one separate neutral measurement per simulated sensor under a known 3000 K blackbody. Compare its geometric mean to the model prediction for that spectrum. Apply the inferred scale to the 25 challenge lights. Mean absolute relative factor errors were 0.096% on peers and 0.154% on main variants. Treating LED-B2 as that blackbody gave 4.56% and 7.31% respectively. These are ideal, noise-free tests with constant injected scale. A single reference cannot establish that a real discrepancy stays constant across illuminants. The known-light test needs extra information beyond a normal frame.

[First sweep](evidence/scale_virtual.csv) · [New lights](evidence/scale_challenge.csv) · [Illuminants](scale_inputs.py) · [First script](scale_virtual.py) · [Challenge script](scale_challenge.py)

## Next physical test

Measure a known diffuse neutral under an independently characterised continuous lamp and test the resulting factor under a second source without refitting. Record the source spectrum or reliable illuminant evidence. Repeat on distinct physical streams with fixed framing where possible. Include a warm LED as a deliberate challenge. Keep raw patch ratios, original neutral, gains, active matrices and light reference together. The 2750 K recollection and the webcam card do not supply that reference. Test the scale on the other light and across exposure before considering a stored per-stream term. A physical M9 under the same lights is needed to establish the intended skin colour.

## Reproduce

From this directory, Python 3.10+ and NumPy suffice for the public checks. For numerical replay use the [private setup](ROUND.md#reproduce), SciPy, openpyxl and the prior spectral inputs. The Bayer comparison also needs the two August ZIPs with the matching legacy JSON files. The separate log check takes a private directory containing just the 89 M9 primary JSONs used here, grouped by matrix signature and sorted by focal length. Originals, identifiers, logs, raw grids and firmware remain private.

```sh
python check_scale.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python scale_bayer.py --archive "$AUTO" --skin-archive "$SKIN" --spectra "$SPECTRA" --raw /path/to/dngs --zips "M9 testing.zip" "tungsten test.zip"
python scale_logs.py --logs /path/to/private-logs --spectra "$SPECTRA"
python scale_raw.py --firmware "$FW" --archive "$AUTO" --skin-archive "$SKIN" --spectra "$SPECTRA" --replay "$REPLAY" --raw /path/to/dngs
for study in virtual challenge ambiguity
do
    python "scale_${study}.py" --firmware "$FW" --gain-archive "$GAIN" --spectra "$SPECTRA"
done
```

Each numerical script compares with its saved results. Add `--write /separate/directory` for new outputs. [Public checks](check_scale.py) cover 474 evidence rows, the earlier replay baseline, and 200 random mixture and scale trials.
