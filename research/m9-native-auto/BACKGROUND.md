# Why the M9 white estimate moves

## What the existing evidence supports

- **Lamp weighting.** In the 4.63 offline scene replay the no-flash firmware estimator received zero weight on 20 captures. All seven lamp shots gave the separate lamp algorithm full weight. Switching Tungsten Guard off does not remove that warmth. Forcing the firmware path is a diagnostic intervention. Measure the actual selector weights before attributing a JPEG cast to the estimator.
- **Skin and greys.** In that replay removing just the added lamp warmth moved the median of seven candidate greys from b* +10.81 to +0.85. The median hue of three skin regions moved from 49.42° to 36.11°, towards red. Yellow fell more than red. The webcam card is uncertified. There is no verified room temperature or matched physical M9 portrait. A 500 K offset, universal 3.5° change or saturation boost cannot be justified by these observations.
- **Colour conversion.** With white held fixed in an earlier history test, a trial conversion changed the median of five indoor skin samples from 55.99° to 66.81°. The largest term for one sample came from the blue row, including a change in the green-to-blue coefficient. The trial combined a previous chart transform and a four-light response fit. Its effect varied with the input colour. Keep colour conversion fixed when testing Auto.
- **M9 arithmetic.** On four separate M9 body records (1.176), the project translation of the 1.216 no-flash algorithm reproduced all four final positions, within one unit per axis before limiting. These checks cover that arithmetic only. A physical incandescent comparison found a median +6.40° mannequin hue shift from measured white to Auto. Applying the full measured-to-Auto gain ratio predicted +5.92°. Applying just the last limit to the wrong starting white predicted +15.46°.
- **Gain order.** With the correct white supplied, a gain change applied in virtual M9 space reproduced the modelled response better in a controlled test. An error in the estimated starting white can erase that advantage. Changing only 41 yellow blocks in a D55 test sent Auto from (268,235) to (255,203) through area weights. Changing grey and yellow together has a different result. No final limit was active. The direction of that movement cannot be explained by a fixed tint.

## Native calibration procedure

Use a matched physical sensor, RAW mode and calibration fingerprint. The prototype handles A and D65 in either order. Read [colour and device calibration matrices](https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#SENSOR_COLOR_TRANSFORM1) and the [estimated camera neutral](https://developer.android.com/reference/android/hardware/camera2/CaptureResult#SENSOR_NEUTRAL_COLOR_POINT) in the same basis. Apply analog balance, CameraCalibration and ColorMatrix once in that order as a matrix product. The tested DNGs used unity analog balance. Never apply calibration twice. Absent, incompatible or unstable inputs should leave the original decision alone.

For each sensor, let U contain columns of the XYZ whites A and D65. Evaluate the corresponding native matrix at each white, divide each RGB result by its green and multiply by the green of the starting matrix C at the same white. These columns form V. The minimum squared change that satisfies both references is

    C' = C + (V − C U) pinv(U)

The native calibration is the input. This constraint is an experimental interpolation choice. The baseline maps the recorded neutral through the inverse interpolated source matrix, then the M9 matrix. The local and midpoint candidates start at the interpolated and mean source matrices respectively. Each re-estimates temperature and signed Duv, applies both target constraints and rescales rows to preserve its predicted white. Green exposure is held constant. Forward matrices do not drive the classifier.

Run the original zone map, brightness and area weights, outside-zone blend and fixed-point limit. Map the final virtual neutral back once if using the phone-domain gain path. Keep lamp gain, added warmth and optional rotations out of this comparison. Class 0 means outside the zones. Rejected blocks have code −1.

**Stable majority** requires all three estimates in 2856–6504 K near the assumed neutral locus (within 0.005 Duv), candidate final neutrals agreeing within 1%, and at least 10 eligible near-neutral cells. A strict majority of those cells (at least 10) must change class and agree between the two alternatives for each cell. Repeat at the centre and eight combinations of ±0.5% perturbations of R/G and B/G. All nine decisions must agree with no more than 1% change in the candidate inverse-mapped white. These are exploratory thresholds. They cannot distinguish every LED.

## Negative controls and limits

A positive mixture of D55, D75, FL9 and A yields the same modelled phone RGB as LED-V2 at equal brightness. [The two rows](evidence/same_white.csv) share all neutral-only inputs. The M9 matrix model assigns class 6 and class 0 respectively. The class difference is a counterexample to a universal solution from a neutral alone. It says nothing about how often these lamps occur.

The real set uses 20 frames with one matrix signature. None passed the stable majority rule using only their recorded whites. One passed with 24 earlier accepted neutral observations from the same stream. On that frame, grey b* fell from +2.01 to +1.40 while a* rose from +0.15 to +0.75. Skin hue moved 42.32° to 40.53°. The card stayed unchanged under the rule. History can absorb genuine lamp tint or a phone Auto bias. The simulated target uses M9 matrices and modelled sample responses. Its coordinates are not a measurement from a physical Leica under those lights.

In the archived comparison Java and Python agreed on 1,368 decisions with identical integer inputs. Three independently projected synthetic grids differed by one coordinate unit because of replicated grey blocks at a rounding boundary. All final positions for the real grids agreed. No decision flag changed.

## Private replay

Use Python 3.10+ with NumPy. Keep the archives and their extracted inputs outside this public repository. Verify the archive names and SHA-256 values against [the manifest](private-archives.sha256).

| Archive | What to resume |
|---|---|
| M9_464_Diagnostics.zip | Historical diagnostic patch, weighting, history and test notes. Check the base revision before considering any patch. |
| M9_Skin_Channel_Tests.zip | Channel attribution and fixed-white skin results. |
| M9_Gain_Order_Tests.zip | Physical M9 checks, gain order, yellow swaps and source response controls. |
| M9_Native_Auto_Tests.zip | Primary replay, 20 derived grids, offline Java probe and companion tables. |

From the extracted native test directory run `python check.py`. With a JDK run `python check.py --java`. Full colour table regeneration uses the owner's existing M9 1.216 image and the instructions in that archive. The other two test suites have their own README files. Preserve private measurement tables separately. Publish only aggregate evidence and synthetic controls here.

The next physical comparison should lock illumination, target, viewing angle and exposure within each pair. Vary the area of a yellow patch without moving the neutral or skin sample. Pair M9 DNG and Standard sRGB JPEG under measured white and Auto with phone RAW. Repeat for daylight, incandescent and a warm LED, then hold back a different lamp and physical stream for validation.
