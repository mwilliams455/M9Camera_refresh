# M9Cam 4.97 · M9 photos in one pass, and a crash when the camera opens

Based on 4.96. Version code 27510. No new switches, no change to any look, exposure or white balance. Every finished
pixel is the same as in 4.96. M10-R and Monochrom photos do not use the new render code.

## The crash (`ZOOMRACE497`)

The test phone (Xiaomi 15 Ultra) reported this from 4.94:

    java.util.ConcurrentModificationException
        at java.util.ArrayList.sort
        at ...capture.ZoomController.setLenses
        at ...capture.CaptureController.configureZoomLenses
        at ...ui.camera.CameraFragment$CameraEventsListenerImpl.onOpenCamera

When the camera opens from closed, the app sets up its list of lenses twice: on the thread that opens the camera
(`onOpenCamera`) and on the UI thread (`onCharacteristicsUpdated`). They normally miss each other by milliseconds. Here
one changed the list while the other was sorting it. The code is the same in every version checked back to 4.79, so
this is not new in 4.94.

- `CameraFragment.refreshLensPillAndZoomModel` runs on one thread at a time.
- `ZoomController` guards its lens list and state with one lock, so a pinch or the zoom wheel never sees a half-built list
  either. A lens switch is announced after the lock is released.
- `CaptureController` puts in the new lenses, the active lens and the zoom scale as one step.

`ZoomLenses497Test` runs both threads at once. On the 4.96 code it fails with the phone's exception.

## Sharpening, colour preparation and colour in one pass (`M9ONEPASS497`)

From the user's own 50 MP photo with 4.94: sharpening 234 ms, colour preparation 456 ms and colour 558 ms. Each step
went over the whole picture (300 MB) and the first two wrote it back; the preparation also stopped for its slowest
worker in every band.

`m9onepass497.inc`: a worker takes 64 rows and does all three steps while the rows are still in its own cache. The
camera picture is only read, so the rows that neighbours share can be worked out again from the original.

- **Same numbers.** The preparation and the colour are the 4.89 code. The sharpening divides with a single-precision
  estimate that the exact remainder then corrects, so its result is the original's whole-number division.
- **Fallback.** All memory is taken before the first pixel is written. If the pass refuses, the camera picture is
  untouched and the three steps render the photo as before.
- Previews still use the three steps.

## The 50 MP noise step (`NOISEWIDE497`)

For pictures wider than 4,096 pixels, `m9noisecancel1b.cpp` works on runs of 256 pixels, which the compiler turns into
vector instructions, and splits the picture into up to 96 bands where it had 14 for 8 workers. A pixel whose new value
lies within 1e-6 of a rounding boundary, or whose neighbours' spread is that close to its limit, is worked out again
with the original arithmetic. Pixels and counts are the same; the two recorded averages agree to 1e-9. Narrower
pictures use the old code.

## Measured on a 4-core computer with the user's own 50 MP frame

| | 4.96 | 4.97 |
|---|---:|---:|
| Sharpening, preparation and colour | 560 to 630 ms | 390 to 460 ms |
| Noise step | about 447 ms | about 355 ms |

The saving on the phone has not been measured. In the JSON, `colourTrial1C.onePass497.status` is `used` when the single
pass drew the photo, with its time in `elapsedMs`; `sharpness.elapsedMs` and `chromaPrepareMs` are then absent.

## Checks

- `host/exact497.cpp`, on host, ARM64 and under the address, undefined-behaviour and thread sanitizers:
  - random photos through the single pass against the three steps: every pixel, padding byte and counter;
  - the sharpening's division against the 64-bit one, and rows that end exactly at the top of the range;
  - random pictures through the 50 MP noise step against the frozen scalar reference, with 1 and 8 workers;
  - searches that raise the noise level until one sample changes, then compare on both sides of that boundary;
  - memory that runs out at every allocation: the result is complete, or nothing was touched.
- The M9 golden render pins the pictures and now also asks which route each photo took. With the single pass made to
  refuse, the same pictures came from the three steps.
- The older noise, colour and sharpening checks (3.46, 3.47, 3.49, 4.10, 4.77, 4.86, 4.89, 4.92) run unchanged.
- 22 deliberate faults, each noticed by `exact497`.

    bash patches/m9onepass497/host/build.sh SOURCE_TREE OUT g++ -w && OUT --rounds 1500 --seed 1
