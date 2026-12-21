# M10-R colour with Alchemy sensor simulation

**21 December 2026 · Offline experiment · Xiaomi 15 Ultra, 8.72 mm main camera**

**Keep the M10-R Standard renderer.** The Alchemy profiles are worth testing as a way to estimate the sensor values that enter it. The red panel moved by 6.63 ΔE76. Across the eight frames, the median change per frame ranged from 0.67 to 1.70. We have no matching physical M10-R capture for these eight phone photographs, so we cannot say which version is closer to Leica.

The two skin samples changed by very different amounts. Neither supports applying one warmth correction across all portraits. The mixed-light door trim stayed warm.

## Eight matched RAW comparisons

Each row uses one exposure rendered twice. **A** uses the existing M10-R Standard colour path. **B** uses an experimental phone-to-M10-R sensor estimate followed by the same colour path. The swatches show the median red, green and blue values in each measured area.

![Eight paired sRGB swatches for Standard and the Alchemy simulation. The largest change is the red panel. The smallest is the second portrait.](swatches.svg)

| Pair | Measured area | Estimated K | Area ΔE76 | Frame ΔE76 | Change in B |
| ---: | --- | ---: | ---: | ---: | --- |
| 01 | Red toy panel | 2,647 | 6.63 | 1.16 | Red moves towards crimson. The panel also brightens. |
| 02 | Skin, portrait 1 | 3,255 | 3.22 | 1.38 | The cheek loses some yellow and gains a little red. |
| 03 | Bramble leaf | 5,311 | 3.39 | 1.33 | The green is lighter and less saturated. |
| 04 | Skin, portrait 2 | 3,110 | 0.70 | 0.75 | The cheek changes very little. |
| 05 | Purple bowl | 3,006 | 4.51 | 0.79 | Purple loses some blue. |
| 06 | Plum paint | 2,554 | 3.20 | 1.70 | The dark plum colour becomes redder. |
| 07 | Ochre paint | 3,218 | 1.47 | 0.67 | The yellow is slightly less saturated. |
| 08 | Door trim | 2,997 | 1.02 | 0.79 | The warm cast remains under mixed light. |

**How to read the numbers.** ΔE76 measures the distance between two colours in CIELAB. Here it measures the change between renders. A larger value says nothing about which colour is more accurate. The first portrait’s cheek went from b\* 20.20 to 17.01, towards less yellow. The second went from 5.96 to 6.08.

[View the measurements (CSV)](measurements.csv) for the two sRGB colours, Lab values, sample bounds, profile weights and channel-limit counts. Pair numbers match the private comparison viewer. The photographs, capture records and commercial profile files remain outside this repository.

## What the replay held fixed

- Each original DNG was matched to its recorded RAW statistics. Both paths shared the same black subtraction, lens shading, AMaZE demosaicing, exposure and selected white balance.
- Both used the same channel limits, CC0 working-space conversion, medium tone curve, CC1 before differential gamma, output gamut mapping, lightness calibration and adaptive noise reduction. Saturation was Standard and sharpness was Low.
- The desktop replay used the project's archived Standard colour code. The capture versions in the CSV identify the original inputs. The experiment did not rerun [4.64 Auto white balance](../../../patches/m10rleica464/README.md) or [4.65 per-lens calibration](../../../patches/m10rautocal465/README.md). It covers still colour only. Live view, Android JPEG encoding and current APK performance remain untested.

<details>
<summary><strong>How the simulation estimates M10-R sensor RGB</strong></summary>


1. Convert the phone's linear sensor RGB through its own recorded D50 transform to linear ProPhoto RGB. Normalise each row so the selected sensor neutral maps to equal channels.
2. For each contributing **Alchemy Leica M10-R 1.1 Linear** profile (StdA and D50), invert the hue/saturation calibration and the white-normalised forward matrix. The profile's creative look table stays off. Normalise the largest input channel to 0.25 for the solve, then restore the original amplitude.
3. Blend the two estimates using the recorded scene temperature `T` in kelvin. Compute the D50 weight as `clamp((1/2580 - 1/T) / (1/2580 - 1/4890), 0, 1)`. StdA receives the remaining weight. The two lamp readings are experimental anchors. One weight applies across the frame.
4. Scale the result by Standard's predicted response to the selected neutral. Resume the existing pipeline immediately before the CA9 channel limits. Retain the original estimate wherever the input is nonpositive or the inverse has no unique admissible solution.

The simulation estimates RGB under a model. It cannot recover a physical sensor's spectral sensitivity from a DNG camera profile. Its accuracy also depends on how well the phone's own calibration represents the scene.

</details>

<details>
<summary><strong>Measurement method, fallback counts and verification</strong></summary>


- The usable image is 3,040 × 4,064 after excluding 16 pixels per edge. Measurements use the 8-bit sRGB render before JPEG compression, converted to CIELAB with a D65 reference white.
- The area score is the median of the pixel-by-pixel ΔE76 values inside one rectangle. The frame score uses every fourth pixel in each direction starting at the top left. For an even count the replay uses the upper middle value. Swatches and Lab components are separate channel medians, so measuring the distance between the swatches can give a different number.
- The CSV uses zero-based portrait coordinates with exclusive right and bottom edges. Temperatures and weights are rounded for reporting. The simulation used unrounded temperatures.
- Of 98,836,480 pixels, 513,362 (0.52%) kept the original estimate. Nonpositive inputs accounted for 510,490 of these. Before the CA9 clamp, 852 pixels newly exceeded a channel bound and 9,827 moved back inside. These are sensor-domain counts, distinct from final JPEG clipping.
- A separate verification used all five phone frames with archived Standard RGB hashes. All five matched before noise reduction at their recorded whites. With the experimental substitution bypassed, the red-toy replay also matched Standard byte for byte after noise reduction. The native inverse agreed with the earlier Python solver on solution validity across 92,968 profile evaluations.

</details>

## Separate tests and what they establish

**Direct replacement on real Leica data.** A different experiment used ten archived M10-R DNG and camera Standard JPEG pairs from the Photography Blog reference set. It changed the camera-to-working transform *after* the sensor values were already known. Across 34,944 aligned 16 × 16 patches, the original path had the lowest mean error in every scene. The table gives each scene equal weight. Estimated whites ranged from 5,250 to 6,186 K.

| Camera-to-working transform | Mean ΔE76 against the Leica JPEG ↓ |
| --- | ---: |
| Existing Standard | **1.022** |
| D50 forward matrix alone | 7.524 |
| D50 matrix and hue/saturation map | 1.857 |
| D50 matrix, map and look table | 1.856 |

This comparison supports keeping Standard's downstream transform. It does not score the upstream phone simulation, tungsten accuracy or a Lightroom export. The [4.31 chart-colour review](../../../patches/m10rchartoff431/README.md) explains why the camera's own JPEG matters for that test.

**Phone controls.** An earlier 30-capture study used sparse RAW averages. Of 9,409 baseline-eligible cells, 9,356 passed the final comparison mask. The median change was 1.37 ΔE76. All 30 synthetic 18% grey controls retained identical output codes by design. These cells and the full-resolution regions above are different samples.

**Lens consistency.** In 184 registered regions across three scenes, nine of ten lens comparisons showed a smaller median chromaticity gap. Only five beat a control that simply reduced chroma by a comparable amount. The comparisons share scenes, so the evidence for better agreement across lenses is limited.

## Next test before changing the renderer

Capture the same chart and independent grey reference with the Xiaomi and a physical M10-R under measured daylight and tungsten. Save the Leica DNG and in-camera Standard JPEG for every exposure. Reserve a repositioned repeat and another light for validation.

Compare predicted and measured Leica R/G and B/G ratios in stops before clipping. Then compare both finished renders with the matching Leica JPEG. Report skin, reds, yellows, greens, blues, neutrals and clipping separately. A change worth shipping should improve held-out predictions and camera JPEG agreement without introducing neutral drift or new clipping problems. Test other sensors separately before generalising.
