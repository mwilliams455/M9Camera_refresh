# M9Cam 3.61 DIGITALZOOM — digital zoom for the M9 colour and Monochrom profiles

Parent: **3.60-metercleanup** (27360). Candidate: **3.61-digitalzoom** (27361). Test build.
No native library changes.

## Why

The lens bar switched between the physical lenses, but pinch and the zoom slider could only land
on each lens's native ratio. PhotonCamera's digital zoom was switched off for the M9 profiles
(`M9UPSTREAM2R`): it cropped the RAW buffer, and the M9 renderers apply lens shading and source
calibration across the full sensor, so the saved photo would not have matched a zoomed preview.

## How it works now (Leica-style digital zoom)

1. **Preview:** digital crop is enabled again (`ZoomController.setDigitalCropEnabled`).
   - The preview zooms with `CONTROL_ZOOM_RATIO`, which always crops about the sensor centre.
   - Pinch and the slider zoom continuously between the lenses.
   - Beyond the longest lens the digital zoom is capped at **4×** for M9 stills (8160 x 6144
     becomes 2040 x 1536), instead of PhotonCamera's 20×.
2. **RAW stays full-sensor:** still requests carry no zoom.
   - `SaverImplementation` records the preview's digital zoom on the frame
     (`ImageFrame.m9DigitalZoom361`) and leaves the RAW buffer untouched, so shading and
     calibration are exactly as before.
3. **Renderers (colour and Monochrom):** the production render is unchanged except:
   - **Tone meter:** the TC20 meter measures the visible crop, using the same downscale, centre
     weighting, weighted median and P98. Restricting the weights alone would leave the
     unweighted P98 seeing highlights outside the frame.
   - **Finished bitmap:** cropped about the centre by the same factor, with an exact pixel copy
     and no resampling. The JPEG has the cropped pixel count, as on Leica cameras.
   - **Edge-placement candidates:** re-renders are cropped the same way, so they are compared
     like for like.
   - **Diagnostics:** `digitalZoom361` records the crop.
4. **DNG files:**
   - The Monochrom linear DNG keeps every pixel and sets a centred `DefaultCrop`, so editors open
     it framed as shot. Its thumbnail is the cropped image.
   - The colour RAW DNG keeps the full frame without crop tags. The native DNG writer has no
     DefaultCrop setter yet; adding one would change `libdngCreator`.
5. **Focus, tracking and spot white balance:**
   - With a zoom ratio set, Camera2 reads AF/AE regions in post-zoom coordinates, where the
     active array is the visible frame. `TouchFocus` and the tracking AF crop now map into the
     active array. Before, at 2× a tap was pulled halfway to the centre and the focus box was
     half size.
   - Spot white balance maps the zoomed result crop back to RAW coordinates.
6. **Slowest speed ("Lens dependent"):** uses the framed focal length, the 35 mm equivalent
   times the digital zoom (24 mm at 2× → 1/60 s, at 4× → 1/125 s).
   - The physical lens stays in the Auto ISO identity, so AE-L survives zooming unless the
     slowest speed changes.
   - Fixed Slowest speed settings ignore zoom.
7. **Switch:** "Digital zoom" (`pref_m9_digital_zoom`, default on) in both menus. Off gives the
   3.60 behaviour: lens switching only.

At 1× nothing changes: the meter code path and the output are identical to 3.60, and the
Monochrom DNG's DefaultCrop is the whole image as before.

## Tests

- `M9ZoomTest` (7, pure JVM):
  - no zoom keeps the whole image;
  - crops are centred and keep the aspect ratio, in either orientation;
  - the 4× limit;
  - post-zoom focus coordinates;
  - result-crop → sensor mapping, including letterbox and offset active arrays;
  - lens-dependent slowest speed with zoom, and identity stability;
  - off without settings.
- Host JVM also passes `M9AeLockTest` 8, `M9AutoIsoRuleTest` 12, `M9DisplayEaseTest` 5,
  `M9MeterTimingTest` 18 (non-Mockito) and `M9AutoIsoTest` 11.
- javac on every changed file: no errors (3.60: none either).
