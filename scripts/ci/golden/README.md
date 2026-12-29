# Golden render check (M9GOLDENRENDER382)

This check proves that a change to the app leaves the M9 colour and Monochrom looks exactly as
they were. It renders fixed synthetic RAW scenes through both cameras' production still cores
and compares the SHA-256 of every output pixel with `expected.json`. Any change to how either
camera renders, however small, fails the check. Output that does not change passes, whatever
code moved.

The `golden-render` job of `verify-m9cam-current.yml` runs it on the newest version of every
branch, in parallel with the build. If it fails, the workflow fails and no release is published.
Since 4.10 the same job also checks the M10-R photo render end to end against
`expected-m10r.json` ([M10-R golden render](#m10-r-golden-render-m10rgoldenrender410)).

## What it renders

`M9GoldenRenderTest` runs both cameras on 4096 x 3072 RGGB RAW frames with radial lens
falloff, a matching lens-shading map, seeded noise and the frozen Xiaomi 15 Ultra
characterisation. Scenes:

- **patches:** a 24-patch colour chart.
- **ramp:** a 12-stop exposure ramp across every hue, clipping at the top.
- **lowlight:** a dim, noisy scene.
- **highcontrast:** a bright sky with a clipped sun over a dark foreground.
- **midtones:** a dim scene without highlights.

The test also covers portrait orientation, 2x digital zoom (both cameras) and an M9 exposure
plan (automatic modes). Since 3.82 each camera also renders the colour chart from an 8192 x 6144
RAW, the main camera's 50 MP full-resolution readout. It calls each renderer's `renderNativeSourceProduction1P`, the call the
capture path makes, by reflection, so the app itself contains no test hooks. These scenes use
the first-run look settings.

Fourteen further M9 colour cases use the 3.94 renderer as their reference. Each RAW has
a Camera2 noise profile, and the test checks that phase-noise processing changed RAW samples
and that chroma preparation ran. A noisy colour ramp covers the four Bayer layouts, ISO
50/800/1600/2500, four illuminants and four orientations. For each combination, the test
renders three settings combinations. Saturation and contrast run at low, standard and high,
with sharpness off, standard and high respectively. All three must give different pixels.
Two full-size cases render the ramp at 4096 × 3072 and 8192 × 6144. Every case pins the
dimensions and all ARGB pixels.

From 5.09 `M9GoldenGpuTest` renders these fourteen once more with **RAW noise filter on the GPU** set to GPU, on Mesa's
software GPU, and compares them with the same pins (`M9_GOLDEN_GPU=1 run.sh …`). It also checks that each photo took that
route: `patches/m9beside509/README.md`.

The test also checks the harness itself:

- each camera renders the same input identically twice;
- a single flipped RAW bit changes the output;
- the exposure plan's intent: up to 4.11 it must change the mid-tone render, because the colour
  core metered to it. From 4.12 the photo is rendered as exposed, so it must not change a pixel;
- no render is blank or flat, so a broken render is never pinned;
- each camera's 50 MP chart matches its 12.5 MP chart: the mean colour of the middle of every
  patch differs by at most 1 code value (8-bit). At 3.82 the largest difference is 0.26 for M9
  colour and 0.03 for Monochrom.
- each camera finishes a dark room whose RAW median sits on the black level (3.88): six in ten
  samples exactly on black, as the remosaiced 50 MP readout of a dim room delivers. This render
  is not pinned; it must complete at full size. In 3.87 the M9 core failed here.
- each camera renders the colour chart from a RAW that received a third of the sensitivity it
  asked for (3.90): with the push the camera applies (`RawSensitivityPush`), the mean colour of
  every patch is within 1 code value of the chart delivered as requested, and without it the
  chart is clearly darker. These renders are not pinned.

From 5.11 the chart is also rendered in Monochrom through each colour filter, and the clipped sun through red
(`patches/monofilter511/README.md`). Besides the pins, every filter must darken the blue patch, reds must go lighter from yellow to
red, greys must stay within 1 code value of the unfiltered chart, and the sun must stay white.

### Where the M9 colour and Monochrom pins come from

- **Monochrom:** 4.33. It makes the grey from weights fitted on two real M Monochrom
  ColorChecker photos instead of eye brightness in daylight (MONOGREY433,
  `patches/monogrey433/README.md`). The golden scenes are lit at about daylight, so all 7
  Monochrom cases change on purpose; neutral greys and output sizes are unchanged. Lamp-lit
  scenes (3500 K and below) would render as before. Up to 4.32 these pins came from 3.68, and
  the 50 MP case from 3.82. The four `monochrom/filter-*` cases come from 5.11.
- **M9 colour:** 4.74. It makes the 4.72 yellow fix every M9 colour photo's colour
  (M9SETTINGSFIXED474, `patches/settingsfixed474/README.md`). The golden scenes are lit at about
  daylight, where the fix is the yellow lift, so 20 of the 23 M9 colour cases change on purpose
  and none changes size. Only strong yellow, yellow-green and orange-yellow pixels move: 0 to
  16.7% of each preview, by up to 54 code values (the ramp) and up to 38 on the charts, with
  colour strength up by a median 3 to 17%. No grey pixel moves. The high-contrast and both
  mid-tone scenes have no colour in the lift's range and are unchanged. Monochrom is unchanged.
  From 4.29 to 4.73 these pins came from 4.29, which halved the golden browns turn to 7°
  (GOLDENHALF429, `patches/goldenhalf429/README.md`): only dark brown pixels moved, 0 to 10.5%
  of each image, by up to 8 code values (ΔE up to 6.3 on the chart preview). 4.28
  (LOOKFIXED428, `patches/lookfixed428/README.md`) made M9 sensor colour, golden browns and
  oranges always on. From 4.12 to 4.27 these pins came from 4.12
  (TONEPLACEMENT412, `patches/toneplacement412/README.md`), which removed the TC20 brightness
  normaliser from the photo; before 4.12 from 3.68, 3.82 (50 MP) and 3.94 (noise-profile and
  look-setting cases).

## How it runs on a desktop machine

- `build_opencv.sh` builds OpenCV 4.13.0 (the version the app bundles) for Linux: core,
  imgproc and the Java bindings. SIMD is fixed at the SSE2 baseline (`-march=x86-64`, whatever the
  system's GCC targets by default) with no runtime dispatch, and IPP and OpenCL are off. CI caches
  the result.
- `build_natives.sh` builds `m9color`, `monocolor` and `m9sharpness` from the version's own
  source, with the app's photographic compiler flags at the x86-64 baseline.
- `bitmap_host.cpp` and `host-include/android/bitmap.h` provide Android's bitmap API over the
  test's Java bitmaps, in Android's RGBA byte layout.
- `run.sh` builds the native libraries, copies the test into the source tree, runs it with
  Robolectric and Gradle, and fails unless it ran and passed. The report, the hashes it
  produced (`actual.json`) and small previews (PPM) go to the report directory. If the check
  could not run, because the build failed or Robolectric could not download its Android
  runtime, it tries twice more, fetching from Google's mirror of Maven Central. A check that
  ran keeps its verdict.
- `test-heap.gradle` gives the test JVM a 3 GB heap for the 50 MP renders: Robolectric keeps
  a bitmap's pixels in a Java array. It applies to this check only.

Robolectric supplies the Android framework, and Mockito fakes the Camera2 metadata the cores
read.

The hashes are the same with Java 17 and Java 21, with OpenCV built in a different
directory, and on Ubuntu 24.04 (GCC 13.3) and Ubuntu 26.04 (GCC 15.2) runners. They are not the phone's pixels: the phone uses ARM code paths, and it uses the
accepted 3.13 binary of `m9sharpness` (and of `monocolor` up to 4.90), while this check builds them from
source. What the check proves is that the same code gives the same pixels from one version
to the next.

## M10-R golden render (M10RGOLDENRENDER410)

`M10RGoldenRenderTest` pins the M10-R photo as the phone saves it. It calls
`M10RNativeRenderer.render`, the call the capture path makes, so every step of the M10-R
render is covered, in order:

- the white balance it chooses from the RAW, including the tint guard;
- the colour matrices it builds from the camera's calibration;
- RAW reconstruction (AMaZE);
- the tone, contrast, saturation and output tables;
- detail and orientation.

Before this check, CI compared only the M10-R's native reconstruction, colour and detail code with
earlier versions. The Java steps that pick the white balance and build the colour matrices had
only unit tests.

It uses the M9 check's scenes and camera calibration, and adds what the M10-R needs: a RAW frame
bound to a direct (non-logical) camera whose image, capture result and request agree, so
automatic white balance takes the same-frame path. The capture settings (contrast, saturation,
sharpness) travel with each render, as they do on the phone.

Before 4.49 the integrated app supplied no request camera context. The
unbound case represents that earlier behaviour. The legacy bound cases continue
to pin the earlier guarded renderer. Since 4.49, the same job also exercises the
M9Cam session and shutter snapshot with independent temperature and tint,
compares quantised preview and RAW chart whites in daylight and tungsten, and
changes the reported Camera2 neutral without changing the RAW. See
`patches/m10rawb449/README.md`.

Cases (26, each pinning the dimensions and every ARGB pixel):

- **scenes:** patches, ramp, lowlight (ISO 3200), highcontrast (ISO 100) and midtones;
- **settings:** contrast low and high, saturation low and high, sharpness low and high, all
  three high and all three low;
- **ISO:** one case in each band of the detail step (up to 160, up to 640, above 640), plain
  and with high sharpness;
- **white balance:**
  - automatic on a bound frame;
  - a tungsten-lit chart and a tungsten-lit dim scene;
  - an unbound frame (the capture cannot prove which camera made the RAW) that falls back to
    the camera's white;
  - manual gains;
- **orientation:** 90, 180 and 270 degrees;
- **size:** the chart at 50 MP (8192 x 6144), with automatic and with manual white balance.

From 5.06 these 26 cases are rendered with M10RSKINLOOK506 switched off (`patches/skinlook506/README.md`) and keep their
pins. Nine `skin506` cases pin it on, its default until 5.19: the chart, the same with the switch set by hand, the ramp, the
high-contrast scene, High saturation (the band route), 270 degrees, two tungsten scenes and 50 MP. Each must differ from its
twin without the look and take the same white balance. The preview of a RAW saved without a JPEG has to change with the
look as the photo does.

From 5.10 three `white510` cases pin photos taken with one of the camera's own fixed whites (`patches/m10rwhites510/README.md`).
A fourth test, `aChosenLeicaWhiteIsTheSameEverywhereAndLeavesAutoAlone`, compares the photo, its RAW, the preview of a RAW
saved alone and the viewfinder for three settings, each with two different opinions of the phone about the light, and
checks that Auto and a measured white give the same pixels as without the setting.

From 5.15 all the cases above are rendered with COLOURSPECKLE515 switched off (`patches/colourspeckle515/README.md`) and keep their
pins. Seven `speckle515` cases pin its default, on. In M9 mode the step comes after the renderer, so the M9 pins are the picture
before it, and two `+speckle515` names (`m9/lowlight`, `m9/patches-50mp`) pin the picture after it. There the test also checks
that no chart colour moves by more than half a code value, or 1.5 where a channel is cut off at black or white.

From 5.16 two `+softgrain516` names (`monochrom/lowlight`, `monochrom/patches-50mp`) pin a Monochrom photo with **Softer grain** switched
on (`patches/monograin516/README.md`). The test first applies the step with the switch off and expects the pinned picture. It also renders
`monochrom/lowlight` in all six tones: each must give the softened untoned picture in its own tone.

From 5.18 four `m9/white-` names pin M9 photos on a chosen white: Tungsten, Daylight and Shade in the light the photo's record reports
(`patches/m9white518/README.md`). From one to the next the grey patch must get warmer without changing brightness, and on
`m9/white-tungsten-sun` the clipped sun must be pure white.

From 5.21 six `m9/colour521-` names pin M9 photos with **Correct the main camera's colours (test)** on, on a camera that counts as the
measured one (`patches/m9phonecolour521/README.md`): between lamp light and daylight, where both halves of the step take part (12.5 and
50 MP, and a clipped sun), in daylight, and under a lamp on Auto and on Tungsten. The test also renders them with the switch off, and with the
switch on for another camera. Both must give the earlier pins, and no grey may move. 5.22 changed the four of them that have daylight in
their light (`patches/m9truelight522/README.md`); the two under a lamp stayed.

From 5.23 that switch is on by default (`patches/m9truedefault523/README.md`). Four `m9/default523-` names leave it alone, as a new installation does:
under a lamp on another lens, and on the measured one between lamp light and daylight, in daylight and under a lamp. The last three must be the pictures
that the switch gives when it is on.

5.24 removed the Tungsten guard (`patches/m9noguard524/README.md`). It had been on in these renders up to 5.23 and acted on twelve of them: five
`m9/colour521-` cases with some lamp in their light and seven `m9/noise-` cases, whose made-up light reads as warm too. Those twelve were pinned again,
from 5.23 with its guard off.

From 5.25 the correction is one for all three modes, with an estimate for lenses that nobody measured (LENSCOLOUR525, `patches/lenscolour525/README.md`).
Six `monochrom/colour525-` names pin Monochrom photos on the measured lens. `m9/estimate525` and `monochrom/estimate525` pin the estimate on another lens,
from a made-up report of the phone's own JPEG colours that stands for the measured numbers. The test also renders them with the switch off and, for Monochrom,
on another lens: that must give the earlier pins, and in the light those were taken in no grey may move. The earlier Monochrom cases leave the switch alone on a lens nobody measured.

From 5.26 a lens can be matched to another one (LENSMATCH526, `patches/lensmatch526/README.md`). The four `match526` names pin the chart taken with a made-up
second lens, which mixes the colours differently and has a slightly wrong calibration, after a match to this one (`LensMatchGolden526.java` makes it from twenty-one
other colours, through the app's code). The test also renders the chart with this lens, on the same setting: no patch may differ by more than 7 code
values and no grey by more than 3, and without the match some must differ by more than four times what is left.

From 5.27 three `even527` names do the same with a second lens whose automatic white is 5% off in red and 4% in blue (LENSEVEN527, `patches/lenseven527/README.md`).
5.33 changed these three by less than one step of 255, because it finds that white more exactly (OWNWHITE533, `patches/ownwhite533/README.md`).

`expected-m10r.json` also pins which white-balance path each case takes and why, for example
`APPLIED/tintGuard` or `BASELINE/VENDOR_CAPTURE_RESULT/OUTSIDE_REFERENCE_RANGE`. The selector
measures some scenes as outside its reference range or without a usable candidate and falls
back, as it would on the phone.

The test also checks the harness itself:

- every bound chart takes the same-frame white balance with its tint guard;
- the unbound and manual cases take their own paths;
- every setting and condition changes the chart's pixels;
- the 50 MP chart matches the 12.5 MP chart within 1 code value per patch when the white is
  held fixed (0.28 at 4.10). The white is held fixed because the automatic selector reads
  single RAW samples, and on this chart the noise alone moves it between about 4860 K and
  5160 K at either size. At 12.5 MP the pinned noise lands at 5160 K, and at 50 MP at 4880 K.
  On the smoother mid-tone scene it picks 4757 K at both sizes;
- the first case renders identically again after all the others, so no state carries over;
- a single flipped RAW bit changes the output;
- no render is blank or flat.

The pins come from 4.11 and hold again from 4.31. 4.11's tone change (TONEINPUT411,
`patches/toneinput411/README.md`) changed every case on purpose; every case kept its white-balance
path and size, and the 50 MP chart still matched the 12.5 MP chart (0.28). 4.11 to 4.29 rendered
every case identically. 4.30 made M10-R chart colour (M10RCHARTCOLOUR417) always on and re-pinned
every case (50 MP match 0.26); 4.31 removed it (M10RCHARTOFF431,
`patches/m10rchartoff431/README.md`), because on real M10-R RAW files it moved colours away from
the camera's own JPEGs, so the 4.11 pins apply again.
The 4.10 pins came from 4.10, and
rendering the same cases with 3.73, the version that added the M10-R, gave identical pixels and
white-balance paths for all 26 cases. 3.73 predates `RawSensitivityPush`,
so for that one comparison the M9 test's ISO-push lines were stubbed out; its scenes and
calibration were unchanged. Raising the high saturation word by one fails exactly the two cases
that use it. The standard saturation word changes nothing, because standard bypasses that stage.

From 5.17 every case is of a lens the app knows, with matrices that are right as they are, as on the phone it is tuned for; no pin
moved. The six `lens517` cases are of a lens it does not know (`patches/lenswhite517/README.md`), three of them with wrong matrices, and
report neither pixel mode nor binning. A test of its own compares the greys through right and wrong matrices, on Auto and on two of the camera's own whites.

From 5.19 the known lens also has measured colours (M10RPHONECOLOUR519, `patches/lenscolour519/README.md`). Every earlier case has them off, as they were by
default up to 5.24, so the pins show that the numbers alone change nothing. Eight `colour519` cases have it on. Each in
daylight must differ from its twin without it, and the two under a lamp must be identical to theirs; the white balance never moves. The
second test renders the live view a third time with it on (`liveViewColour519`), expects the meter not to see it, and compares the
photo, the viewfinder and the RAW's look with each other.

From 5.20 M10RSKINLOOK506 is off by default (`patches/skindefault520/README.md`). The cases from 5.06 to 5.19 now switch it on themselves and keep
their pins. Five `skin520` cases leave it alone: one as a new installation takes it, two that must equal the pins from before 5.06, and two with the
phone's colours of 5.19. The untouched live view must equal `liveView`.

From 5.25 the measured colours are on by default (LENSCOLOUR525). `lens525-patches` leaves the switch alone and must equal `skin520-colour519`.
`skin520-new-installation` leaves it alone too and was pinned again. Three more are of a lens the app does not know: without the estimate, with it, and with it
under a lamp, where nothing may change. The estimate must not move the white balance.

From 5.26 there are three `match526` cases, as above, with the second lens matched to the known one: on Auto, and on a white of the camera's own in daylight and under
a lamp. Those two are compared with the known lens's pictures. Auto is not, since the selector moves with the noise of a frame.

From 5.27 there are two `even527` cases: the same lens with an automatic white of its own, on Auto and on a white of the camera's own in daylight.
5.33 changed both by less than one step of 255 (OWNWHITE533, `patches/ownwhite533/README.md`).

From 5.28 there are two `meter528` cases: the photo's RAW is averaged as the save does it (M10RMETER528, `patches/m10rmeter528/README.md`). One comes out darker than the meter wanted and is developed
1.9 stops brighter, the other is bright enough and must be the same picture as `lens525-patches`.

### Exposure meter and live view

A second test, added in 4.11, renders a grid of 64,000 colours (40 levels per channel) through the
two contexts the M10-R builds besides the photo: the exposure meter's (`exposureContext1B`) and the
live view's (`previewContext1A`). It does so at Low, Standard and High contrast, each with Standard
and High saturation, and compares the 12 outputs with the `meter` and `liveView` pins in
`expected-m10r.json`. It also writes them to `actual-meter.json`.

- **meter** pins come from 4.10 and still hold in 4.31. The meter decides exposure, so these
  should move only when a stage means to change how the M10-R meters. The meter keeps the
  uncorrected colour matrix, so chart colour never moved it.
- **liveView** pins come from 4.11 and hold again from 4.31. The live view takes the photo look,
  so they move with the photo pins: 4.30 (chart colour always on) changed all six, and 4.31
  restored them. From 5.06 they are taken with M10RSKINLOOK506 switched off.
- **liveViewSkin506** pins the same six at the default, on. The meter is rendered both ways against one set of pins.
  The test also compares the photo, the live view and the look inside RAWs on one grid (`M10RSkinRoutes506`).

Run on 4.10, the test matches all six meter pins and fails all six live-view pins, as intended.

`build_m10r_natives.sh` builds the M10-R's native libraries from the version's own source, with
the targets and photographic flags of its `CMakeLists.txt`, at the x86-64 baseline. `run_m10r.sh`
runs the check as `run.sh` runs the M9 one.

## Running it locally

Needs a full JDK (with AWT, for OpenCV's JNI detection), ant, cmake, g++ and the Android SDK:

```sh
bash scripts/ci/golden/build_opencv.sh ~/.cache/m9-golden-opencv
python3 scripts/ci/prepare_382.py /tmp/m9
bash scripts/ci/golden/run.sh /tmp/m9/PhotonCamera_382 ~/.cache/m9-golden-opencv/libopencv_java4130.so /tmp/golden-report
```

The M10-R check takes the same arguments and needs a version that has the M10-R (3.73 or later):

```sh
python3 scripts/ci/prepare_411.py /tmp/m9
bash scripts/ci/golden/run_m10r.sh /tmp/m9/PhotonCamera_411 ~/.cache/m9-golden-opencv/libopencv_java4130.so /tmp/golden-m10r-report
```

## When the look changes on purpose

Re-pin only for a deliberate change to how M9 colour, Monochrom or the M10-R render:

1. Run the check.
2. Look at the previews in the report.
3. Copy the new hashes from `actual.json` into `expected.json` (M10-R: the hashes and the
   white-balance paths into `expected-m10r.json`, and the `meter` and `liveView` hashes from
   `actual-meter.json` when those change).
4. Say in the commit which renders changed and why.

A refactor such as the camera registry must pass without re-pinning.
