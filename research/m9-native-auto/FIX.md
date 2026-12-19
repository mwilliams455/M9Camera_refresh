# How close is the M9 colour research to a device test?

19 December 2026 · [Research index](README.md) · [Daylight and LED tests](DAY.md)

**The indoor white-balance change is ready to compare in an experimental build.** The existing lamp treatment explains a large part of the yellow cast in this set. Start with a white-only comparison. Replacing the colour conversion alone made the cast worse. A permanent sensor calibration and wholesale removal of the historical matrix H need separate evidence.

This is an offline comparison using archived 4.63 decisions, including a Java test on the desktop. No APK, running preview, renderer change or new physical captures are part of this study.

## Which change helped?

The 4.63 replay gave its firmware-derived Auto estimate zero weight in these 20 frames. Sixteen frames had nonzero lamp weight. All seven indoor grey examples had full lamp weight. The extra lamp warmth remains separate from Tungsten Guard. Improving firmware calculations without changing when they are used would therefore have missed these examples.

The table uses the full RAW grid at original exposure. Grey cast is mean CIELAB chroma C* of the seven candidate grey regions. Lower means less colour on a surface assumed to be neutral. Positive b* indicates yellow. Skin is mean hue angle on three lamp-lit hand or forearm regions. There is no measured target hue.

| Experiment | Grey C* | Grey b* | Lamp skin | Webcam light patch b* |
|---|---:|---:|---:|---:|
| 4.63 reference | 11.37 | +10.93 | 49.90° | +6.49 |
| Keep the same white and remove H alone | 13.54 | +13.34 | 56.2° | +7.69 |
| Keep the same white and use the newer native conversion without H | 15.31 | +15.21 | 58.1° | +10.91 |
| Remove only extra lamp warmth, keep existing conversion | **1.34** | +1.03 | 36.93° | −1.99 |
| Use projected M9 Auto at full lamp weight, keep existing conversion | **1.41** | +0.59 | 35.40° | +6.20 |
| Blend in projected M9 Auto and native conversion using lamp weight | 1.60 | +0.46 | 42.00° | +10.03 |
| Switch both only with full lamp weight and a supported change to starting white | 2.96 | +1.76 | 42.00° | +10.03 |

Removing extra warmth reduced mean grey chroma by 88.2%. Projected Auto with the existing conversion reduced it by 87.6%. Both reduced chroma on all seven indoor greys. The difference between their means is too small to choose a winner. The webcam card has no certified target. The warmth-only treatment moved its patch to a* −3.54 and b* −1.99, toward green and blue. The projected native version made it yellower.

With the scored regions hidden from the new white estimate, projected Auto with existing conversion gave grey C* 1.28. The blended native option gave 1.38. The original lamp decisions and the no-extra-warmth control use archived full-frame inputs in both runs. This is a sensitivity check of the new method. It is not an independent second set of scenes.

## What stops us shipping it?

- **Skin varies with exposure.** At the original exposure the native blend moved average lamp skin hue by −7.90°, with individual changes from −15.43° to +3.13°. At one stop darker the mean change was +1.59°. At one stop brighter it was −5.15°. A fixed skin rotation would act in the wrong direction on some samples. The exposure sweep rescales linear patches with the inferred white locked.
- **Scope matters.** The blended conversion moved the six other skin regions an average +9.80° toward yellow. The stricter switch kept all six other and both window skin regions unchanged and reduced chroma on six of seven indoor greys. One grey remained at 12.51 C*. This rule was explored on the same archive. It could switch abruptly between adjacent frames. Its unchanged cases retain the historical conversion.
- **The physical reference is missing.** No paired Leica M9 photograph under the same light establishes how much warmth to retain. The grey candidates and repeating subjects are from one phone calibration. The three lamp skin areas are not a portrait validation set. A reduction in grey cast does not measure percentage similarity to Leica.
- **The app path still needs integration.** Check live preview, JPEG and the DNG profile against each other, verify stability through mixed light and verify a second physical RAW stream. Keep current behaviour on unsupported frames. The desktop comparison does not time Android or exercise the shutter.

I would test the current output, removal of the extra lamp warmth and the projected firmware decision with colour held fixed on the same RAW. Include the scoped native conversion as a fourth comparison to evaluate the pink-versus-yellow tradeoff. Keep flash off. An independent warm room, daylight and a daylight-colour LED with the same neutral and skin in frame are more useful now than another unconditional channel adjustment.

## Implementation and controls

[Rendering experiment](fix_route.py) · [Choices](evidence/fix_choices.csv) · [Region table](evidence/fix_raw.csv) · [Packing](evidence/fix_packing.csv)

The trial uses all 20 original grids for routing and 16 digest-checked Bayer files with scored regions. It reuses the [broad neutral and nearest projection](START.md), firmware-derived M9 1.216 Auto positions and limit, [Standard paired chroma packing](ROUND.md), and [native colour response](WARM.md). No new history, handset lookup or Adobe profile is fitted. The baseline matrix contains H. The native conversion omits H, retaining the shared spectral model. Tungsten Guard is off throughout. The app look includes the 7° Golden Browns maximum and Oranges. The Standard control omits both. Measurements use adjacent Bayer superpixels, fixed archived exposure and sRGB before JPEG encoding. The earlier 4.64 study used a different sampling and aggregation path, so small numerical differences are expected.

The control without extra warmth interpolates the reported phone neutral and the archived unmodified lamp estimate in log space at the original lamp weight. The full-lamp option switches only at weight 1 with valid blocks and final log distance ≤0.6. The stricter option also requires a change from the reported neutral under the broad rule. The blend uses the same lamp weight to interpolate the phone and experimental whites in log space, then interpolates the existing and native matrices at the resulting white. The zero-weight branch keeps the original output. The experiment covers the archived zero-M9-share branch only. It does not implement the transition through bright scenes.

[Desktop Java fixture](FixTrial.java) · [Nearest projection helper](fix_nearest.patch) · [Cross-check](fix_java.py) · [Results](evidence/fix_java.csv)

The Java fixture recomputes the starting white from the grid, then uses the unbuilt 4.64 test harness with an empty history. The starting white, pre-limit and post-limit positions, valid counts, distance decision and final white agreed with the Python study on 20/20 full phone grids, 16/16 masked grids and 514/516 simulations. Tolerances are 1e−8 for source ratios and 1e−6 for final ratios. The Java solver rejected two HP1 discharge-light cases on main variants with a nonpositive intermediate XYZ component. The test records these as skipped. The supported simulations cover the same 43 spectra and twelve response models as the prior studies. Java parity here covers white estimation only.

## Reproduce

Run from this directory with assertions enabled. The public aggregate check uses Python and NumPy. Numerical comparisons need the [prior private inputs](TWIN.md#reproduce) and the extracted M9_464_Diagnostics.zip local-tests folder with its Java stubs and JDK. The Java check works on a temporary copy and does not edit the original or assemble Android. The numerical scripts check the published tables by default.

```bash
python check_fix.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
shared=(--spectra "$SPECTRA" --archive "$AUTO" --skin-archive "$SKIN")
python fix_route.py "${shared[@]}" --replay "$REPLAY" --firmware "$FW" --raw "$ORIGINALS" "$CARDSET"
python fix_java.py "${shared[@]}" --host "$DIAGNOSTICS/local-tests"
```
