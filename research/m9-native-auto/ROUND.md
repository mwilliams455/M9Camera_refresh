# M9 chroma rounding and the historical chart correction

19 December 2026 · [Research index](README.md) · [Starting white](START.md) · [Chart history](CHART.md)

**Keep the existing chroma arithmetic. Keep the historical chart term H provisionally.** The native paired conversion already agrees with the M9 1.216 colour packer. Removing H moved all 11 measured skin regions towards yellow. That movement was already present at the Standard RGB output. The improved white projection makes chart removal look better in one Auto simulation, but the answer changes with the reference white.

This is an offline investigation. No app, APK, white balance selector, colour space or camera default changed. All primary comparisons use Standard contrast, Standard saturation, sRGB and Tungsten Guard off. The tests isolate the packing step by disabling Golden Browns and Oranges first and restoring them as separate controls.

## What the firmware does

In the supplied 1.216 BF561 image, the two `Run` callers at `0xff610800` and `0xffa10b20` call `Process_FPGA_YCrCb` at `0xff6032d0` and `0xffa03090` respectively. The first 880 bytes of the two 896-byte routines are identical. The three differing bytes belong to the alternate luma-only call at offset 880. The host replay uses the first full-colour span of 742 bytes, covering 267 instruction bundles. [Image checks and exhaustive test](round_pack.py)

Both halves of each 16-pixel row use the same signed arithmetic. In the first copy, the final Cb shifts are at `0xff6033fc` and `0xff6034ca`. The Cr shifts are at `0xff603446` and `0xff60350c`. The [Analog Devices Blackfin programming reference](https://www.analog.com/media/en/dsp-documentation/processor-manuals/Blackfin_pgr_rev2.2.pdf#page=106) defines `>>>` as an arithmetic shift. For the final 14-bit shift this means floor division, including for negative values. Neither channel adds half a code before this shift.

Let R, G and B below be **sums** over two horizontally adjacent RGB8 pixels. Each is in [0, 510]. The equivalent integer calculation uses Python floor division. The stored byte adds 128 to the signed result.

```python
cb = ((1 - 2765*R)//2 - (5427*G)//2 + 4096*B)//16384
cr = (4096*R - 3430*G - 666*B)//16384
```

The +1 at `0xff6033ee` and `0xff6034bc` is part of halving one Cb product. It can change that intermediate integer. Omitting it produced zero final byte differences over this RGB8 domain. Keep the exact operation order for fidelity. For two identical pixels of RGB (162, 123, 106), the signed inputs to the final quantisation are about −15.08 and +20.88. The M9 packs **112, 148**. Rounding to nearest would pack **113, 149**.

### Exhaustive comparison

A fresh host translation ran the firmware routine. Separately, a host compiler built the arithmetic directly from [the repository's C++ source](../../payload/app/src/main/cpp/m9color_jni.cpp#L464-L484). The test reads the packed MCU bytes, before any conversion back to RGB.

| Comparison | Cb differences | Cr differences | Pairs with either difference |
|---|---:|---:|---:|
| App versus firmware | 0 | 0 | 0 |
| Add 8192 before the final shift | 66,716,415 | 66,716,415 | 100,075,868 |

[Counts](evidence/round_packing.csv) cover all **511³ = 133,432,831** distinct sum triples with one legal pixel pair per triple. The near-75% disagreement for nearest integer weights sum triples equally, so it cannot predict a percentage of real photographs. Both luma bytes were also checked with zero discrepancies. The test covers this colour path through packing. The hardware JPEG encoder, chroma upsampling, final device JPEG and live preview remain unverified.

## Same white, two colour conversions

The [new projection](START.md#two-whites-to-recover) uses the active calibration and the current frame only. It chooses a supported neutral from RAW blocks, projects that neutral to the nearest point on the assumed sensor white curve, and runs the existing no-flash Auto model including the firmware limit. Its inverse gives the final phone white. The diagnostic forces Auto. The [archived selector](RELATIVE.md#did-sunlight-cause-the-lamp-result) gave it zero weight on these grids. No stored white history, Adobe profile or device-specific offset enters the estimate.

Each pair uses the **same final white and exposure**. The experimental conversion with H is `(2F + H B) / 3`. Without H it is `(2F + B) / 3`. F is the improved four-light fit, B is the balanced Kodak conversion and H is the [historic matrix fitted to one review chart](CHART.md#what-changed-in-the-test). H acts upstream of the firmware curve. Its removal reduces blue disproportionately in the lamp samples as shown by the [row tests](START.md#why-skin-still-moves-with-white-balance-locked).

### Original DNGs

We verified the digests, reconstructed the 600-block grids and checked the archived tile means for 16 DNGs from one phone calibration. These include seven lamp scenes, six further frames with skin, two window-light shots and one webcam card. Three lamp scenes have both grey and skin measurements. Every block touching a scored tile was removed from the source search and Auto for the main comparison. Similar surfaces can still occur elsewhere.

The trial uses adjacent 2 × 2 Bayer superpixels. The translated Standard colour routine and then its 4:2:2 packer process the individual samples. For the Lab measurements we use the common app RGB inverse. Across all white, chart and exposure controls the compiled app inverse agreed with the replay on **6,420,224 pairs**. This sample count includes repeated treatments. The experiment omits a full demosaic, noise processing and JPEG compression. The [direct byte measurements](evidence/round_chroma.csv) bypass the RGB inverse altogether.

| Region, original exposure | Frames | H retained | H removed | Mean change |
|---|---:|---:|---:|---:|
| Lamp skin, hue | 3 | 36.78° | 39.04° | +2.26° |
| Other skin, hue | 6 | 64.76° | 67.13° | +2.37° |
| Window skin, hue | 2 | 59.79° | 62.71° | +2.92° |
| Candidate lamp greys, b* | 7 | +0.585 | +0.619 | +0.035 |
| Webcam card light patch, b* | 1 | +8.88 | +9.33 | +0.45 |

Numbers are means of per-frame medians. Changes use unrounded values. Higher b* is yellower. In this range increasing hue goes from red towards yellow. All 11 skin regions moved towards yellow, by **+1.96° to +3.36°**. Mean Cb fell in every skin frame, including −0.39 codes on average in the lamp group. There is no matched physical M9 shot to assign an absolute error to these changes.

With H retained the lamp greys averaged b* +17.01 for the reported neutral and direct projection, +14.55 when changing only the source search, +2.39 when changing only the projection and +0.58 when changing both. This separates the large effect on greys from the small H effect. The webcam card is uncertified. Its patch still shows warmth and should not set a universal offset.

### Was the hue change created by rounding?

| Mean hue change on removing H, 11 frames | −1 EV | Original | +1 EV |
|---|---:|---:|---:|
| Standard RGB before packing | +2.232° | +2.438° | +2.663° |
| Firmware packing and common RGB inverse | +2.231° | +2.442° | +2.668° |
| Counterfactual nearest integer | +2.297° | +2.514° | +2.731° |
| Firmware packing with 3.5° Golden Browns and Oranges | +2.116° | +2.435° | +2.622° |
| Firmware packing with 7° Golden Browns and Oranges | +2.068° | +2.335° | +2.661° |

The EV controls scale linear exposure while holding white fixed. The effect on absolute hue can be much larger than the effect on this paired difference. On lamp skin with H retained, the improved white gives 36.78° with firmware packing and 33.05° with nearest integer. The earlier **4.25°** comparison also reproduces, at 40.62° versus 36.37° with white locked to the sampled grey. That comparison used a different white. Neither is evidence of an app rounding bug.

The 7° control compiles the native [Golden Browns](../../patches/goldenbrowns418/) and [Oranges](../../patches/oranges423/) functions with the [4.29 reduction](../../patches/goldenhalf429/). The 3.5° control repeats the earlier research maximum for Golden Browns only. Both use a 7° maximum for Oranges. These are separate from H and the disabled Tungsten Guard.

[Measurement code](round_raw.py) · [C++ controls](round_look.py) · [Region measurements](evidence/round_raw.csv) · [Native checks](evidence/round_rawcheck.csv)


## Why the simulated winner changes

The simulation has five response assumptions for one main calibration and seven published sensor response models with synthetic native matrices. The 23 test lights exclude all four lights used to fit F. The primary reference uses a matrix-derived M9 white and a digitised KAF-18500 colour response. Each simulated patch is a pair of identical pixels. The replay uses the same firmware Standard colour and packing routines on the target and candidate. It reproduces the [earlier results](evidence/start_native.csv) at 0.5× exposure.

Each cell gives **H retained → H removed**. Lower means closer to the simulated target. Scores are mean Euclidean distances in the CIELAB a*, b* plane across 960 skin spectra or ten test colours, excluding lightness. These are model comparisons with a shared Kodak target. The counts represent model and light combinations.

| White and gain control | Main skin | Other skin | Main colours | Other colours |
|---|---:|---:|---:|---:|
| Earlier direct Auto | 8.64 → 8.82 | 7.25 → 7.41 | 8.53 → 8.17 | 6.54 → 6.17 |
| Improved projection, Auto | 6.00 → 5.63 | 4.61 → 4.18 | 7.04 → 6.48 | 4.58 → 4.10 |
| Improved projection, Auto, alternative reference white | 5.79 → 5.92 | 5.54 → 5.66 | 6.71 → 6.20 | 5.69 → 5.41 |
| Reference Auto gain returned through the new inverse | 1.82 → 2.16 | 2.62 → 1.97 | 4.43 → 3.79 | 3.42 → 2.71 |
| Identical Auto gain applied after balanced conversion | 1.62 → 2.25 | 1.97 → 1.69 | 4.47 → 3.80 | 3.16 → 2.47 |
| Exact neutral, Auto bypassed | 1.62 → 2.25 | 1.98 → 1.70 | 4.65 → 3.99 | 3.26 → 2.52 |

- **Estimated Auto.** Under the main reference, dropping H improved skin on 81 of 115 main cases and 116 of 161 peer cases. Both skin and test colours improved together on 75 and 111 respectively. The other models' LED subset worsened on skin from 4.18 to 4.41, even as test colours improved from 4.08 to 3.80.
- **Reference white only.** Switching the target white to the digitised sensor response (`qeWhite`) keeps the candidate pixels fixed. With the first reference all 12 model averages favoured dropping H on skin. With this alternative, 11 of 12 favoured keeping it. Both groups still improved on average for the ten colours.
- **Check the packed values directly.** Before the RGB inverse the mean Cb/Cr distance for skin fell from 6.23 to 5.92 and 4.46 to 4.16. With the alternative white these changed from 5.88 to 6.02 and 5.64 to 5.83. The reversal survives in the original chroma codes.
- **Hold warmth fixed.** In `sharedGain` the native conversion uses the known scene neutral. Both candidate and target receive the exact same virtual M9 Auto gain in M9 space. Grey error is zero. Removing H then hurts main skin on **95 of 115** cases while helping the other models on **98 of 161**. The main mean b* residual moves from +0.12 to +1.46. Under estimated Auto it moves from −3.78 to −2.55. The same added yellow compensates for a blue bias in one test and adds a yellow bias in the other. This control has privileged information unavailable to a phone.
- **Change the fit.** The native-matrix-only fit also improves estimated Auto skin on average with H removed, from 6.84 to 6.37 and 5.11 to 4.52. When gain is shared, the main result again weakens, from 2.75 to 2.93.
- **Change rounding on the candidate alone.** With the target still using firmware packing, nearest-integer Auto errors under the main reference were 6.31 → 5.77 and 5.00 → 4.45. All four are higher than their firmware equivalents. The absolute hue can look less yellow while the match gets worse.

[Code](round_virtual.py) · [All gain and fit controls](evidence/round_virtual.csv) · [Light averages](evidence/round_light.csv) · [Model averages](evidence/round_model.csv) · [Post-pack controls](evidence/round_finish.csv) · [Replay checks](evidence/round_virtualcheck.csv)

## Decision and next measurement

Leave the paired arithmetic alone. Keep H available as a separate variable while validating the improved white. This study gives no evidence of an M9 firmware requirement for H. Its benefit depends on the white and sensor response model. The seven candidate greys and the uncertified webcam card cannot resolve that dependence.

The useful reference is a physical M9 RAW plus Standard sRGB JPEG and corresponding phone RAW under the same light. Include a neutral beside skin and several saturated colours, with clipping avoided. Pair measured white and Auto under tungsten, warm LED and daylight. Score the measured-white pair first to identify the response error. Then compare the Auto change. Preserve the actual app selector decision because the lamp branch can bypass the tested Auto model. A single phone's result cannot set a universal sensor correction.

## Reproduce

From `research/m9-native-auto` run `python check_round.py` with Python 3.10+ and NumPy. The [public check](check_round.py) independently counts the alternative rounding results using floor division and verifies the 745 rows in nine tables, including prior baselines. Rerunning the actual firmware tests requires local owner-supplied inputs.

The private host harness is in `M9_1216_Renders.zip`, SHA-256 `df5e52bcd6b5d95bb51329562b188bd017d81eed2c4c7cd9dc278ebfa56412e0`. Use the Replay directory with its existing 1.216 image at `firm/current/firmware/m9-1_216.decrypted.upd`. The loader checks the image and code digests, caller targets, both copies and shift sites. Use the [earlier private inputs](START.md#reproduce), all 16 DNGs containing measurements, SciPy, openpyxl and a little-endian Linux host with C and C++17 compilers. Keep Python assertions enabled.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
REPLAY=/path/to/Replay
FW="$REPLAY/firm/current/firmware/m9-1_216.decrypted.upd"
AUTO=/path/to/M9_Native_Auto_Tests
GAIN=/path/to/M9_Gain_Order_Tests
SKIN=/path/to/M9_Skin_Channel_Tests
SPECTRA=/path/to/numeric-inputs
(cd "$REPLAY" && python prepare.py && python firm/build.py)
python round_pack.py --replay "$REPLAY"
python round_raw.py --replay "$REPLAY" --firmware "$FW" --archive "$AUTO" --skin-archive "$SKIN" --raw /path/to/dngs
python round_virtual.py --replay "$REPLAY" --firmware "$FW" --gain-archive "$GAIN" --spectra "$SPECTRA"
```

The preparation step verifies two files from the [pinned GNU disassembler source](https://github.com/RTEMS/sourceware-mirror-binutils-gdb/tree/63def2bd222982608eb94470165782f0d24c06df). The host translation covers selected instructions and paths. The [Standard replay](round_render.py) checks the RGB bytes against the study implementation before measuring packed chroma. By default each command checks its CSVs. Add `--write /separate/directory` to regenerate them. Only scripts, notes and aggregate measurements are committed.
