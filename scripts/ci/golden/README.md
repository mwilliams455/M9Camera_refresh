# Golden render check (M9GOLDENRENDER382)

This check proves that a change to the app leaves the M9 colour and Monochrom looks exactly as
they were. It renders fixed synthetic RAW scenes through both cameras' production still cores
and compares the SHA-256 of every output pixel with `expected.json`. Any change to how either
camera renders, however small, fails the check. Output that does not change passes, whatever
code moved.

The `golden-render` job of `verify-m9cam-current.yml` runs it on the newest version of every
branch, in parallel with the build. If it fails, the workflow fails and no release is published.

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

The test also checks the harness itself:

- each camera renders the same input identically twice;
- a single flipped RAW bit changes the output;
- the exposure plan changes the mid-tone render;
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

## How it runs on a desktop machine

- `build_opencv.sh` builds OpenCV 4.13.0 (the version the app bundles) for Linux: core,
  imgproc and the Java bindings. SIMD is fixed at the SSE2 baseline with no runtime dispatch,
  and IPP and OpenCL are off. CI caches the result.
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
accepted 3.13 binaries of `monocolor` and `m9sharpness`, while this check builds them from
source. What the check proves is that the same code gives the same pixels from one version
to the next.

## Running it locally

Needs a full JDK (with AWT, for OpenCV's JNI detection), ant, cmake, g++ and the Android SDK:

```sh
bash scripts/ci/golden/build_opencv.sh ~/.cache/m9-golden-opencv
python3 scripts/ci/prepare_382.py /tmp/m9
bash scripts/ci/golden/run.sh /tmp/m9/PhotonCamera_382 ~/.cache/m9-golden-opencv/libopencv_java4130.so /tmp/golden-report
```

## When the look changes on purpose

Re-pin only for a deliberate change to how M9 colour or Monochrom render:

1. Run the check.
2. Look at the previews in the report.
3. Copy the new hashes from `actual.json` into `expected.json`.
4. Say in the commit which renders changed and why.

A refactor such as the camera registry must pass without re-pinning.
