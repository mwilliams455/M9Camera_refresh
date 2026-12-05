# M9Cam 3.87: save 50 MP photographs from a sensor described at its binned size

On the Xiaomi 15 Ultra with the module that unlocks the 50 MP stream, the camera sends an
8192 x 6144 RAW but still describes its sensor as 4096 x 3072: the pixel array, pre-correction
array and active array are all 4096 x 3072 at 0,0, and there are no maximum-resolution sizes or
binning factor. M9 colour and Monochrom work out where the RAW sits on the sensor (its Bayer
phase) from those sizes, and refused any RAW that did not match one of them:

    PHYSICALSOURCEAGNOSTIC1A cannot prove RAW sensor origin for 8192x6144;
    pixel=4096x3072; pre=0,0:4096x3072; active=0,0:4096x3072

The render stopped 10 ms in. M9 colour saved the DNG but no JPEG and no Leica profile; Monochrom
said "Photograph could not finish saving". The same failure is in the 3.85 log at 20:46.

The gallery also stopped responding on a 50 MP DNG (the 20:48 report): it read the DNG's
orientation with ExifInterface on the main thread. ExifInterface reads a file as a stream and keeps
every byte it passes so it can go back, and the Leica profile is appended at the end of the DNG
with a new first directory, so it held about 100 MB and the app waited on memory.

## Changes

- **`RawReadoutOrigin`** finds the RAW's place on the sensor for every renderer. It checks, in
  order: the pixel, pre-correction and active arrays (as before, with the same evidence names);
  on Android 12 and later, the maximum-resolution arrays; then an exact 2, 3 or 4 times readout of
  one of those arrays in both directions, with the origin scaled by the same factor. When Android
  reports a binning factor, only that factor is accepted. Anything else still fails closed. The
  50 MP RAW above starts at 0,0, so it takes the same exact RGGB path as 12.5 MP.
- **M9 colour and Monochrom** use it, so the 50 MP RAW renders and the JPEG and Leica profile are
  saved. Their failure messages for an unproven size now also list the maximum-resolution arrays
  and binning factor when Android reports them.
- **M10-R perspective** maps a RAW that is 2, 3 or 4 times the pixel array or pre-correction
  array, as it already mapped a binned one. Before, a 50 MP RAW from this camera skipped the
  perspective correction with `raw_field_of_view_unavailable`.
- **Gallery.** `DngTags` reads a DNG's orientation and photo details by seeking to the tags: the
  8-byte header, the first directory, its sub-directories and the Exif directory, a few kilobytes
  for a DNG of any size. The full-screen DNG view, its preloading and the photo details panel use
  it; values are formatted as ExifInterface gave them. Other files still use ExifInterface.
- **Large-RAW checklist rule 9** (`docs/large-raw-renderers.md`, `scripts/ci/large_raw_check.py`):
  a file that refuses a RAW it cannot place on the sensor must use `RawReadoutOrigin.resolve`, so
  a renderer added later cannot bring this failure back. The golden render repeats each 50 MP case
  with the sensor described at 4096 x 3072 and requires the identical picture.

## Unchanged

- Every RAW whose size matches a reported array: same origin, same evidence, same picture. The
  golden render's pinned hashes are unchanged.
- Rendering speed and memory: the origin is worked out once per photograph from a few integers.

## Verification

Run `python3 scripts/ci/prepare_387.py DEST` to reconstruct the app.

- `RawReadoutOriginTest`: earlier origins and evidence for reported sizes; 8192 x 6144 from a
  sensor described at 4096 x 3072 starts at 0,0; an offset array's origin is scaled; the
  maximum-resolution arrays; a reported binning factor must agree; sizes that prove nothing still
  fail; and the M9 colour and Monochrom renderers accept the 50 MP RAW and still refuse 8000 x 6000
  with the same message as before.
- `M10RUnbinnedMappingTest`: the unbinned factor for M10-R perspective.
- `DngTagsTest`: a DNG whose first directory sits after 1 MB of image data, read through a
  channel and through the content resolver; big-endian with the image in a sub-directory; a
  damaged Exif directory; files that are not a classic TIFF.
- Golden render (`scripts/ci/golden`): both 50 MP cases render identically with the sensor
  described at 4096 x 3072.

## Still needs a device

- A 50 MP M9 colour and Monochrom photograph with the module: JPEG, DNG and Leica profile saved.
- Colours of the 50 MP JPEG and DNG against a 12.5 MP photograph of the same scene. Android gives
  one colour filter layout for the camera (RGGB), and the renderers and DNG writer use it for the
  remosaiced 50 MP readout too.
- Opening a 50 MP DNG in the gallery and its photo details.
