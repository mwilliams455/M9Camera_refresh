# Can RAW scenes identify both calibration whites?

19 December 2026 · [Research index](README.md) · [Earlier multi-light study](STABLE.md)

**The two channel factors can be calculated automatically once the light references are known. The archive does not establish their identity.** In a blind test a 2600 K continuous source and D55 produced almost the same change in sensor white as A and D65 on all 12 models. On held-out phone captures the repeatable split made the lamp greys yellower. Keep this experiment off the production path.

## What changed on the phone captures

We froze each candidate before running the previous 16 separate Bayer files. We excluded the scored regions from the 600-block white estimate, retained the previous broad starting-white rule and projected to the nearest native white. The project's firmware-derived M9 1.216 no-flash Auto chose the final white including its limit. Standard sRGB, Tungsten Guard off, no amber adjustment, no historical chart multiplier H. No production code or settings changed. The previous common fit appears as a comparison only.

| Forced test on the main stream | Red / blue divisors | Mean b* on 7 lamp greys | Mean absolute b* | Limit hits | Hue on 3 lamp skin regions | Hue on 2 window skin regions |
|---|---|---:|---:|---:|---:|---:|
| No basis adjustment | 1 / 1 | +0.56 | 1.17 | 2 | 38.14° | 63.55° |
| Earlier common fit | 0.7801 / 0.7801 | +0.07 | 1.36 | 2 | 37.65° | 65.11° |
| Closest RAW pair | 0.7182 / 0.8717 | +7.34 | 7.34 | 7 | 47.11° | 65.33° |
| Pair with repeated support | 0.7231 / 0.8702 | +6.94 | 6.94 | 7 | 46.84° | 65.13° |
| Same pair, common component only | 0.7932 / 0.7932 | −0.07 | 1.06 | 2 | 36.82° | 64.83° |
| Whole-scene median without phone prior | 0.7993 / 0.7915 | −0.15 | 1.04 | 1 | 36.77° | 65.33° |

Positive b* goes toward yellow. Absolute b* measures distance from neutral on this axis. A camera may intentionally retain warmth. Skin hue here measures movement, with no known correct hue or matching physical M9 JPEG. The uncertified webcam card was held out. Its light patch moved from +10.01 to +19.02 b* under the repeated split. There is little evidence for choosing between the two lowest absolute errors on seven greys.

### Where the yellow appeared

The repeated split increases input R/B by 20.3% relative to a common scale. The mean projected starting temperature for the lamp greys moved from 3063 K to 2851 K. These are model coordinates. The actual source temperatures were unmeasured.

We retained the candidate's downstream colour conversion in all four rows. We varied the projected white and the green level of that projected white separately, holding the scene brightness input fixed. Block changes include rejections.

| Input to no-flash Auto on 7 lamp greys | Changed block decisions | Limit hits | Mean final b* |
|---|---:|---:|---:|
| Original input | 0% | 2 | +0.56 |
| Only the 6.34% level increase | 1.05% | 2 | +0.57 |
| Only the new white projection | 17.33% | 7 | +6.94 |
| Both changes | 16.98% | 7 | +6.94 |

With both changes the greys were already +1.57 b* before the limit. The final decision added 5.38 b* on average. The three lamp skin regions moved from 41.91° before the limit to 46.84° after it. With the original final white locked they were 38.05°. This isolates the starting projection as the main trigger. Changing the warmth limit to compensate would hide the input problem.

[Region results](evidence/twin_raw.csv) · [Projection and level controls](evidence/twin_trace.csv) · [Packing checks on 21,184,512 evaluated pixels](evidence/twin_packing.csv)

## How the automatic search works

The [matcher](twin_native.py) uses the effective native A and D65 XYZ-to-sensor matrices including calibration and analogue balance once. Apply each to its own standard white. Let pA and pD be the resulting two coordinates in log(R/G), log(B/G). For observations i and j let m be the corresponding measured coordinates.

- Compare mᵢ − mⱼ to pA − pD using the larger absolute coordinate difference. A fixed red and blue bias cancels.
- For the closest ordered pair on different dates estimate log divisors as the mean of mᵢ − pA and mⱼ − pD. Exponentiate each independently. The green divisor stays at one.
- Estimate the common component as the geometric mean of the divisors. The remaining split changes R/B. Divide the RAW grid and starting white by the same diagonal. Return the final white to the original basis once and make both colour lookups in the calibrated basis. At locked final white, (RAW / D) / (white / D) equals RAW / white.

RAW uses the earlier [white cluster](start_white.py) around the reported neutral. It requires 60 close blocks and a 1.5× brightness span, otherwise it falls back to the reported white. The blind control takes the median log ratios of all usable blocks. The shape variant adds a small penalty for disagreement with predicted centred colour covariance. The repeated variant requires supported RAW whites with colour spread above 0.06, ranks by distinct dates supporting both ends within 0.03 log units, then takes medians by date and endpoint. Its exploratory gate requires three dates per end, six dates overall and a bounded range of solutions. Results above deliberately force proposals through the replay even when that gate declines them.

No model name, device-specific gain, Adobe profile, historical adjustment, measured patch identity or rendered feedback enters the fit. Generic reference spectra remain in the existing downstream sensor conversion and the simulated evaluation. Recovering two channel divisors does not recover the full spectral response of a CCD.

## Evidence available on the real sensors

The [Bayer reader](twin_dng.py) uses the RAW directory, black and white levels, CFA order and four positional gain maps. It hashes the Bayer payload to check disjointness from all 20 earlier originals, including the 16 scored. In the 79-file pool, 64 had an exact effective matrix match to one of the seven earlier stream signatures. Two reported whites had different numerical precision from the others. The main analysis sets them aside as a provenance precaution and includes them in a sensitivity check. Precision is never used to recognise a lamp.

| Matrix signature | RAWs | Dates | Warm / cool observations | Supported RAW whites |
|---|---:|---:|---:|---:|
| 1, original main | 55 | 19 | 7 / 40 | 38 |
| 2 | 4 | 4 | 0 / 4 | 1 |
| 3 | 2 | 2 | 0 / 0 | 1 |
| 6 | 1 | 1 | 0 / 0 | 1 |

The warm and cool counts use earlier model bands below 3800 K and at least 5500 K for description only. One main reading is beyond the model range. Three other signatures had no qualifying RAWs. All 44 main observations above 5300 K together yielded no close RAW pair at 0.03.

The repeated solution had two warm and five cool supporting dates. Omitting each date in turn changed its worse channel by at most 0.91%, yet none of the 19 folds met the gate. Including the two additional whites changed the result to 0.7138 / 0.8835. The blind median moved as much as 24.74% across date folds despite its low grey error.

We also held back 85 earlier sensor-white records on 22 dates after excluding the fitting dates and matching whites. At fixed corrected R/B, test whether mixtures in the [earlier lamp set](STABLE.md#could-the-apparent-shift-be-light) can explain the remaining common scale. All 17 close RAW pairs passed 90% date-weighted coverage even at zero margin. Red ranged from 0.544 to 0.770 and blue from 0.753 to 1.122 among them. This permissive test cannot choose the right split.

[Counts](evidence/twin_pool.csv) · [Pair search](evidence/twin_matches.csv) · [Date omissions](evidence/twin_dates.csv) · [Independent dates](evidence/twin_support.csv)

## Controlled recovery tests

The [scene generator](twin_scenes.py) uses five simulated response variants for one calibration and seven comparison models with published response curves and simulated native matrices. The 144 trials per condition combine 12 models and 12 scene draws. They share scene seeds across models. Each trial has four shuffled visits to each of 16 lights, 240 tiles per visit, variable exposure, noise, clipping and differing mixes of smooth reflectances, skin, near-neutrals and strongly coloured surfaces. Reported whites receive log noise of standard deviation 0.035. Each visit counts as one occasion.

The positive set contains A and D65. In the negative set 3200 K and 7200 K replace them. Fourteen distractors remain unchanged, including continuous, daylight, LED and fluorescent sources. We injected divisors of 0.74 and 0.86, then repeated with unity to check for false corrections. Success requires both recovered factors within 3% of truth. The following table tests forced guesses before gating.

| Method with unequal true factors | Correct with references | Correct without references |
|---|---:|---:|
| Reported white | 51 / 144 | 8 / 144 |
| Whole-scene median | 106 / 144 | 2 / 144 |
| Closest RAW pair | 142 / 144 | 14 / 144 |
| RAW plus covariance | 140 / 144 | 0 / 144 |
| Repeated support | 79 / 144 | 9 / 144 |
| Perfect neutral measurements, unknown lamps | 144 / 144 | 0 / 144 |
| Identified lamps, RAW estimates | 144 / 144 | — |

The closest RAW pair passed the 0.03 separation test in every missing-light trial. With perfect neutrals it selected 2600 K and D55 on every model. At unity those two sources imply false red factors of 1.084–1.091 and blue factors of 0.906–0.920. Repetition cannot turn that separation into a source identity.

### Require two pairs on four occasions

A [second test](twin_confirm.py) used 12 fresh draws per model. Each of four RAW estimates must have support. All four implied log divisors must fit within the stated tolerance per channel. Competing admissible quartet means separated by over twice that tolerance veto the result. These are exploratory choices.

| Trials with unequal factors, 144 each | Accepted at 0.005 | Wrong among accepted | Accepted at 0.02 | Wrong among accepted |
|---|---:|---:|---:|---:|
| Exact references | 111 | 0 | 99 | 13 |
| Smooth light variation between visits | 0 | 0 | 62 | 11 |
| References missing | 0 | 0 | 49 | 49 |
| Deliberately filtered replacements | 110 | 110 | 137 | 137 |

The drift test adds random smooth spectral tilt and a broad green component, each with log coefficient standard deviation 0.02. A wider threshold can admit an alternative that vetoes the first match. On the real data no signature met the four-occasion test at or below 0.02. Stream 1 first passed at 0.03, where 67 of 144 ordinary missing-light simulations passed and all 67 were wrong.

The [constructed ambiguity](twin_ambiguity.py) goes further. For each sensor we filtered both lamps smoothly and changed the diagonal from unity to (0.9, 1, 1.1). We constructed 26 bounded, smooth reflectances per sensor that give the same RAW triples under both explanations, in both scenes, within 1.1 × 10⁻¹⁴ of normalised signal. The sensor matrices remain fixed. This establishes an ambiguity even with coloured objects and no noise. It gives no estimate of how frequently this occurs in photographs.

[Scene results](evidence/twin_scenes.csv) · [Four-occasion tests](evidence/twin_confirm.csv) · [Phone thresholds](evidence/twin_confirmed_pool.csv) · [Ordinary and constructed alternatives](evidence/twin_ambiguity.csv)

### Does a correctly identified pair help the renderer?

We froze the first simulated draw per model and scored 43 other spectra. We used the [earlier nominal Kodak and M9 Auto target](STABLE.md#controlled-transfer-to-other-sensors), 960 separate skin reflectances, ten held-out colours, exact test neutrals and the nearest projection. Lower mean distance in the CIELAB a*, b* plane is closer to this model.

| Unequal true factors | Seven comparison models, skin / colours | Five main variants, skin / colours |
|---|---:|---:|
| No adjustment | 7.69 / 6.97 | 7.88 / 7.99 |
| Closest RAW pair with references available | 5.60 / 5.28 | 6.49 / 6.86 |
| True divisors | 5.62 / 5.29 | 6.49 / 6.86 |

Rounding, model errors and firmware decisions can let a slightly inaccurate estimate score marginally better. On the unity control, forcing the repeated solution from a missing-light set raised main-variant skin error from 6.49 to 8.06. [Held-out rendering results](evidence/twin_virtual.csv)

## Decision and next test

Keep the two-channel solver as an offline diagnostic. There is no basis here to remove production H, hard-code 0.7932, loosen the M9 limit or add a warmth offset. A useful calibration session needs independently characterised warm and daylight sources. Automatically measure the same diffuse neutral from RAW under each, compare the two implied channel pairs and verify the frozen result on a third source and exposure bracket. Separate physical RAW streams by effective matrix pair. Paired physical M9 captures would establish intended skin colour and retained warmth.

## Reproduce

Run from this directory. The [public checks](check_twin.py) use Python 3.10+ and NumPy. The numerical scripts use the [previous inputs](STABLE.md#reproduce). POOL1 through POOL4 are the private 7, 4, 35 and 33 DNG batches in order. ORIGINALS and CARDSET contain 16 and four original files respectively. The scripts compare against saved evidence by default. Add `--write /separate/directory` to generate tables.

```bash
python check_twin.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
study=(--spectra "$SPECTRA" --logs "$LOGS" "$EXTRA" "$PAIRED"
       --pool "$POOL1" "$POOL2" "$POOL3" "$POOL4" --raw "$ORIGINALS" "$CARDSET")
for part in pool support confirm
do
    python "twin_${part}.py" "${study[@]}"
done
for part in raw trace
do
    python "twin_${part}.py" "${study[@]}" --archive "$AUTO" --skin-archive "$SKIN" --replay "$REPLAY" --firmware "$FW"
done
python twin_scenes.py --spectra "$SPECTRA"
python twin_ambiguity.py --spectra "$SPECTRA"
python twin_virtual.py --spectra "$SPECTRA" --gain-archive "$GAIN" --firmware "$FW"
```
