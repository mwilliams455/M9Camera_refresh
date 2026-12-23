# Large-RAW checklist for renderers

M9Cam can be switched to the main camera's 50 MP full-resolution readout (8192 x 6144). Every
still renderer must take it: M9 colour, Monochrom, M10-R and any renderer added later. This
checklist says what that takes. `scripts/ci/large_raw_check.py` enforces rules 1, 2, 5, 6, 9, 11 and
12 on every build, and the golden render enforces rules 8, 9, 10 and 12 for M9 colour and
Monochrom.

Memory scales with the frame. Each byte per pixel of working memory costs 12.6 MB at 12.5 MP and
50 MB at 50 MP.

## Rules

1. **Accept an 8192-pixel long side.** Check the RAW against `MAX_RAW_LONG_SIDE` (8192), not the
   4096 x 3072 design size. Limits that only scale or clamp, such as the exposure meter's
   1600-pixel image, are fine.
2. **Keep whole-frame working buffers out of the Java heap.** The app's Java heap is about
   512 MB in all (`largeHeap`). On Android, `ByteBuffer.allocateDirect` is backed by that heap, so
   a 50 MP RGB16 plane from it uses 300 MB of it. Allocate whole-frame buffers with
   `M9NativeFrameBuffer` instead.
3. **Do not add another whole-frame Java array.** M9 colour keeps one: the normalised RAW
   `short[]` (2 bytes per pixel), which lens shading, now native, corrects in place. Monochrom keeps one too, the
   samples of its linear DNG, and none when that DNG is off (4.91). Its separate steps, used when
   the one-pass render declines, still need the normalised RAW as well.
4. **Read Java arrays in place from native code.** Use `Get<Type>ArrayElements` released with
   `JNI_ABORT`, or a direct buffer. A `Get<Type>ArrayRegion` copy of a whole frame doubles that
   frame's memory. Android's runtime hands out large arrays without copying.
5. **Close what you allocate, as soon as possible.** Close an `M9NativeFrameBuffer` in a
   `finally`, after every OpenCV `Mat` that wraps it is released. Free finished bitmaps once the
   JPEG and DNG review are made, as M10-R does.
6. **Admit photographs through the shared capture budget.** Use `M9PrimaryRenderQueue` or
   `MonoSaveQueue`, or read `RawCaptureBudget` in your own queue (a class named `...SaveQueue`
   or `...RenderQueue`). At 50 MP the budget allows two photographs in flight instead of three.
   From 4.79 those numbers are the minimum: admit through `RawCaptureBudget.mayAdmit(held)`,
   which accepts more (up to 6 at 50 MP, 8 below) while Android reports free memory for one
   more RAW plus a render's working set, and give your executor `RawCaptureBudget.QUEUE_CAPACITY`
   waiting places.
7. **Work in bands where the algorithm allows.** AMaZE converts one 256-row band window at a
   time (3.81) instead of the whole frame.
8. **Prove it in the golden render.** Add a 12.5 MP case and a 50 MP case to
   `scripts/ci/golden/M9GoldenRenderTest.java`. The 50 MP colour chart must match the 12.5 MP one
   to within 1 code value per patch. A change that is not meant to alter the look must leave
   every pinned hash unchanged.
9. **Find the RAW's place on the sensor with `RawReadoutOrigin.resolve`.** A camera can deliver
   its full readout while describing the sensor at the binned size: with the module that unlocks
   the 50 MP stream, the Xiaomi 15 Ultra sends 8192 x 6144 but reports a 4096 x 3072 pixel array
   and no maximum-resolution sizes. `RawReadoutOrigin` accepts the reported arrays, Android's
   maximum-resolution arrays, and an exact 2, 3 or 4 times readout of a reported array; anything
   else still fails closed, because a guessed origin can swap the Bayer phase. In 3.86 and
   earlier, M9 colour and Monochrom refused the 50 MP RAW here and saved no JPEG. The golden
   render repeats each 50 MP case with the sensor described at 4096 x 3072 and requires the same
   picture.
10. **Finish a frame whose RAW sits mostly on the black level.** The remosaiced 50 MP readout of
    a dark room puts more than half of its samples exactly on black, so the RAW median is 0 and
    any ratio or stop count over it has no value. Android's JSON refuses NaN and infinity, and a
    refused number in notes written while rendering ends the photograph. Write such a value as
    `null` (M9 colour's `putFinite1A`). In 3.87 M9 colour saved no JPEG for a dark 50 MP
    photograph this way. The golden render takes a dark room through M9 colour and Monochrom.
11. **Give the DNG's lens-shading map the whole frame.** A DNG carries the camera's lens-shading
    map as GainMap opcodes; a reader spreads the map over the image and corrects only inside the
    opcode's area. Take the area from `DngGainMapArea.of`: for a RAW exactly 2, 3 or 4 times the
    active array it is the whole image. In 3.88 and earlier the area was the reported
    4096 x 3072 active array, so a 50 MP DNG was corrected only in its top-left quarter and
    Lightroom showed a seam through the middle.
12. **Render the sensitivity the photograph asked for.** The 50 MP stream delivers at most about
    ISO 800: asked for ISO 2500, it returns a RAW exposed at ISO 801 with the shutter as
    requested. Take the white level you normalise with from `RawSensitivityPush` (built from
    the capture request and result), and use its effective ISO and noise-profile scaling for
    anything that depends on ISO. The RAW then reads as if the requested sensitivity had been
    delivered. A DNG writer adds `baselineExposureEv()` to its BaselineExposure and writes
    `recordedIso()` as its ISO, so the DNG reports the same ISO as the JPEG. In 3.89 and
    earlier a 50 MP photograph above ISO 800 came out dark, and EV compensation seemed to do
    nothing. In 3.90 the DNG still reported the ISO the sensor delivered (ISO 800 beside a JPEG
    at ISO 2000). The golden render checks that a chart delivered at a third of its sensitivity
    and pushed matches the chart delivered as requested.
13. **Expect a preview frame's result up to half a second after the frame.** With the 50 MP RAW
    stream configured, the 15 Ultra reports a preview frame's capture result 0.27 to 0.46 s after
    the frame (12.5 MP: within 33 ms). A live view that pairs each drawn frame with its own result
    finds none when it draws. Use the newest result for what the view shows, and keep anything
    the shutter relies on to exact pairs. In 3.91 the M10-R live view needed a result within
    100 ms of its frame, so at 50 MP it showed the camera's own picture instead of the M10-R
    look. A live reading that sets exposure must not be thrown away for arriving late: up to
    4.74 the M9 colour meter and tone probe needed a result within 150 ms of the frame, so at
    50 MP they never ran and M9 Auto exposure fell back to the phone's (the 7 December 18:47
    sidecar: result 0.30 s after the frame, `rendered_meter_unavailable_or_stale`). From 4.75
    (`M9LatePair475`) such a reading waits up to 1 s for its frame's own result, looked up by
    exact sensor time, and is used only if that result has the exposure and white balance the
    reading was drawn with. The Monochrom meter already takes results up to 1 s old. The
    M10-R live view treated a late draw as display only until 4.83, so at 50 MP its live meter
    did not run. 4.84 (`M10RLatePair484`, off by default) lets its meter grids wait in the same way
    and records how early the phone reports a frame's exposure (`delivery484`).

## Not yet checked on a device

- **Pixel-tuned settings.** Sharpening radii, detail scales and the noise model are tuned in
  pixels on the 12.5 MP readout. At 50 MP the same radius covers a quarter of the area, and the
  remosaiced readout's noise is not the 12.5 MP sensor's. Check each renderer on a 50 MP device
  capture before relying on it.
- **DNG noise filter.** The M9 DNG noise filter stays off above 32 MP, so a 50 MP DNG is written
  unfiltered. It should be switched on only after it has been checked on a 50 MP device readout.
- **Colour filter layout of the remosaiced readout.** Android gives one colour filter layout
  for the camera (RGGB on the 15 Ultra), and the renderers and DNG writer use it for the 50 MP
  readout too. Check the colours of a 50 MP JPEG and DNG against a 12.5 MP photograph of the
  same scene.

## Where things stand (3.93)

Java heap used by one M9 colour or Monochrom still render:

| | 12.5 MP | 50 MP |
|---|---|---|
| 3.81: normalised RAW (2 B/px) + RGB16 plane from `allocateDirect` (6 B/px) | 100 MB | 400 MB, had the 4096 limit not turned 50 MP away |
| 3.82: normalised RAW only; the RGB16 plane is in native memory and freed at once | 25 MB | 100 MB |

In 3.82 the M9 noise and demosaic step also reads the normalised RAW in place, instead of copying
it into native memory (2 B/px: 25 MB at 12.5 MP, 100 MB at 50 MP).

M10-R already used native memory for its working planes; 3.81 removed its whole-frame float
conversion and its Java RAW copy.

In 3.87 the gallery reads a DNG's orientation and photo details by seeking to its tags
(`DngTags`). ExifInterface read the file as a stream and kept every byte up to the Leica profile,
which is appended at the end: about 100 MB for a 50 MP DNG, on the main thread, and the gallery
stopped responding.

In 3.88 the M9 tone notes write `null` for a value with no meaning, so a dark photograph whose
RAW median sits on the black level is saved.

In 3.89 the DNG's lens-shading map covers the whole 50 MP frame, for M9 colour, Monochrom and
M10-R.

In 3.90 M9 colour, Monochrom and M10-R render a 50 MP photograph at the sensitivity it asked
for when the camera delivers less (`RawSensitivityPush`). The JPEG reports that sensitivity,
and the DNG, stored as the sensor delivered it, opens at the same exposure. A capture that
received what it asked for renders exactly as before.

In 3.91 every DNG of such a photograph reports the ISO its JPEG reports: M9 colour, Monochrom
(the linear DNG and the optional sensor DNG) and M10-R. The Monochrom sensor DNG now also opens
at the JPEG's exposure; in 3.90 it was saved without the push.
The M10-R JPEG reports the sensor's ISO instead of twice it (Photon's ISO scale on the 15 Ultra).

In 3.92 the M10-R live view keeps its look at 50 MP. When no result within 100 ms of a frame has
arrived, the newest result (up to 1 s older, received in the last 250 ms) supplies the colour,
for display only: it runs no live meter and acknowledges no frame, so the shutter's exposure is
unchanged.

In 3.93 a 50 MP M9 colour photograph renders faster, with the same pixels and the same DNG
profile bytes: the AMaZE noise weighting builds a row at a time (about 20% faster on the host),
the diagnostic RAW fingerprints are skipped with diagnostics off and read the buffer directly
with them on, and the DNG profile's look table is built on up to four threads.

In 4.85 the M10-R render uses up to 8 workers instead of 4, with the same pixels. Its noise filter needs
42 MB of planes per worker at 50 MP, so the number of band workers there is limited by memory
(`BAND_SCRATCH_BYTES` in `m10rDetail4A.h`): 4 at 50 MP, 303 MB in total, as before. Raising that limit
raises the peak of a 50 MP save.

In 4.86 the M10-R demosaic uses AMaZE's vector path on arm64, as M9 has since 3.50, and the M9 noise and
colour-preparation steps do less work for the same bits. `patches/fasterfullres486/README.md` has the time
each step takes at 50 MP on the phone.

In 4.87 all three modes write their JPEG in 64-row strips on up to 6 cores (`StripJpeg487`), with the pixels
Android's encoder gives. It holds the finished file in memory (about 20 MB at 50 MP) until every strip is ready,
so that any problem can still leave the photo to Android's encoder. The M10-R demosaic also loads its input on
all its workers and writes straight into the band's Java array, which saves a 12 MB copy of each band.

In 4.88 the renderer and the other controls can be changed while photos are saving. The two renderer queues take
turns (`capture/RenderTurn488`) and share one count of photos in memory, so there is still one render at a time.
A new queue must be a `RenderTurn488` and be counted in both admission checks. The M9 quiet-colour noise step
works on runs of pixels without branches (`NOISEVECTOR488`), for the same bits in under half the time.

In 4.89 the rest of the M9 photo's per-pixel work does the same (`COLOURRUNS489`): colour preparation, colour and
tone, the noise estimate, the GPU noise finish and the demosaic's rounding. A shorter formula is only used with a
proven error bound, and samples near a rounding boundary go to the original code. RAW scaling writes straight into
the Java array, so M9 no longer keeps a second normalised frame (100 MB at 50 MP) in native memory between photos.
Since 4.90 only the pixel pairs that need the original code go there (`PAIRS490`); 4.89 sent their whole run, which
undid the gain in warm scenes.

In 4.90 the M10-R photo's per-pixel work does the same (`M10RRUNS490`): RAW scaling, colour and tone, the noise step
and the write into the turned picture, which is now native. The noise step keeps a few rows per worker instead of
planes for a whole band, so `BAND_SCRATCH_BYTES` no longer decides how many workers a 50 MP photo gets. The demosaic
reads the RAW array in place and holds the band's array while it runs, so no JNI call may be made in between.

In 4.91 one native pass renders the Monochrom photo, from the RAW to the turned picture and the samples of its linear
DNG (`MONORUNS491`). Each worker keeps a few rows, so a 50 MP photo no longer needs the 300 MB RGB16 plane or the 100 MB
normalised RAW. The JPEG goes on to the gallery before that DNG is written. `libmonocolor.so` is built from source from
this version on; up to 4.90 the installer carried the accepted 3.13 binary, which the same source rebuilds exactly.

In 4.92 the M9 photo is demosaiced while the GPU is still filtering its RAW noise (`M9OVERLAP492`). One thread feeds the
GPU strip by strip, and up to 8 plain threads (not OpenMP) take 512 x 128 windows whose filtered rows are back. The noise
planes are kept for two strips instead of the whole frame, about 230 MB less at 50 MP. Lens shading, the return from the
shading scale and the meter's reduction are native too (`M9STEPS492`); the last two check themselves against the phone's
OpenCV before they are used. OpenMP's threads now rest after 1 ms instead of 200 (`KMP_BLOCKTIME`): while they spin they
hold the cores that the next step's own threads need.

The M9 live RAW preview is switched off (`M9LivePreview1A.ENABLED`). Zero-shutter-lag RAW buffering
is never used by an M9-pipeline camera (`CaptureController.isZslMode`).
