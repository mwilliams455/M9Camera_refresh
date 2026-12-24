# M9Cam 4.98 · Monochrom photos saved sooner, and "RAW only" saves Monochrom photos again

Based on 4.97. Version code 27511. No new switches, no change to any look, exposure or white balance. Every Monochrom
JPEG holds the same picture, and the same bytes, as in 4.97. M9 and M10-R photos do not use the new code.

## RAW only (`DNGONLY498`)

With the app set to save the RAW alone, 4.91 to 4.97 lost every Monochrom photo. The renderer wrote the name of the JPEG
into the photo's record; there is no JPEG in that mode, and the error ended the save. That line is older, but until 4.90
the DNG had been handed over before it. 4.91 moved the DNG behind the JPEG, and so behind the error. `MonoSave498` in the golden render now takes a photo through the whole save queue in each of the three
modes (JPEG, JPEG and RAW, RAW only) and opens what came out.

## The JPEG of a grey picture (`JPEGGREY498`)

The strips of 4.87 were copied from the Bitmap into Java, from there into a buffer for OpenCV, converted from colour to
grey and compressed, and the compressed strip was copied back twice. `jpegstrip498.h` reads the finished Bitmap in place
and writes the strip once. It only does what this case needs: grey pixels, 4:2:0, the standard tables, and whole
numbers throughout, so its bytes are those of the encoder it replaces.

- A strip with a pixel that is not an opaque grey goes to the usual encoder, and so does everything if the app's library
  does not load, or the tables are not the ones the encoder knows.
- The file is opened and its start is prepared on the calling thread while the strips are compressed.

## Written once

The photo's EXIF used to be added after the JPEG was complete, which writes the whole file a second time.
`M9JpegFinalizeQueue.withExif` now lets the same `ExifInterface` code add it to a small file holding only the start of
the JPEG, checks that nothing else in it changed, and the photo is written with that start. If that fails, the JPEG is
written without EXIF and the old rewrite adds it.

## After the JPEG

- The brightness record (`edgePlacementGate1A`) needs every pixel; it is now summed while the strips are compressed.
- The rest of that record, the RAW's thumbnail and freeing the Bitmap no longer hold the JPEG up.
- M9's edge placement, which the Monochrom renderer evaluated but never applied, keeps its record and loses its unused
  second render.

## In the photo's JSON

`jpegEncoder487.greyStrips` counts the strips the new encoder made (all of them, normally).
`jpegExifWrittenWithPhoto498` is true when the file was written once. `afterJpegElapsedMs498` is the work that no longer
comes before the JPEG. `jpegRecycleElapsedMs` is gone. The saving on the phone has not been measured.

## Checks

- `host/exact498.cpp`, on host, ARM64 and under the address and undefined-behaviour sanitizers:
  - random strips against a plain encoder written from the JPEG standard: every byte;
  - every quantiser of the standard tables at every value it can meet;
  - the brightness record against a pixel-by-pixel count;
  - pictures with one coloured or transparent pixel are refused.
- `GreyStrips498Test`, `MonoExif498Test`: the fallbacks, and the finished file against the one the rewrite makes.
- The golden render saves every Monochrom picture both ways and compares the files, and `MonoSave498` checks from the
  photo's own record that the new route was taken.
- `StripJpegDeviceTest`, on an Android emulator with the packaged libraries: the same file from OpenCV and from the app.
- 28 deliberate faults in the encoder, each noticed by `exact498`.

    bash patches/monojpeg498/host/build.sh SOURCE_TREE OUT g++ && OUT 20000 1
