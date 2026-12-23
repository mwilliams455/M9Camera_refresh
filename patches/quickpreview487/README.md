# M9Cam 4.87 · Quick preview, and JPEGs written on several cores

Based on 4.86. Version code 27500. No new switches, no change to any look, exposure or white balance.
Every finished pixel is the same as in 4.86.

## Quick preview (`QUICKPREVIEW487`)

A 50 MP photo takes 5 to 9 seconds to finish, and until then the gallery button showed the photo before it.

- When the exposure starts, the app copies what the viewfinder shows and puts it in the gallery button, with
  three dots that mean "still processing".
- Tapping it opens that picture on the whole screen, labelled "Processing…", with a button to the gallery.
- When the finished photo is saved, it takes the preview's place in the button and in the open picture, and the
  mark goes. If saving fails, the preview goes and the button returns to the last saved photo.

**It is never a file.** The copy stays in the app's memory: not in the gallery, not in a backup, not shareable.
An app that is closed half way leaves nothing behind.

**Which photo the button shows.** The newest shot. An older photo that finishes later never replaces a newer
one, saved or not. The shot is matched to its photo by sensor timestamp, then by file name, not by guessing
which came last (`m9/QuickPreview487`). A shot ends when its first file is saved, when its save ticket ends, when
no queue takes it, or when the capture fails.

**Locked phone.** Locking removes every preview from the screen and from memory. Previews from the locked
session may show, as its photos may, but tapping still asks to unlock.

The preview is the viewfinder: smaller, before noise reduction and sharpening, and in Monochrom or with a filter
only as close as the viewfinder is. It does not finish the photo sooner or allow the next one sooner. The mark is
still, not animated, so it costs the renderer nothing.

The photo record (`quickPreview487`) says how long after the press and the exposure the preview appeared.

## JPEGs in strips (`JPEGSTRIPS487`)

`Bitmap.compress` goes over the picture twice, on one core, to make compression tables for that one picture. At
50 MP that took 1.1 s in the 4.85 M10-R photo, after the render.

`StripJpeg487` cuts the picture into strips of 64 rows, compresses them on up to 6 cores with the standard
tables, using the libjpeg-turbo in the app's OpenCV, and joins them with restart markers. Those are part of the
original JPEG standard. Strips meet on the edge of a 16-pixel block, so no block is changed by the cut.

**Same quality, checked for every photo.** Android's own encoder first makes a tiny JPEG at the same quality.
The strips must have exactly its quality tables and colour sampling, and the file carries its colour profile.
Nothing is written before every strip is ready, so on any problem, or for a picture this does not suit, the
photo is saved by Android's encoder as before. The record (`jpegEncoder487`) says which encoder wrote the photo,
and why if it was Android's.

On the user's three 50 MP photos, with the app's code and OpenCV 4.13 on a 4-core x86 host:

| | Android's encoder | Strips | File size | Decoded pixels |
|---|---|---|---|---|
| M10-R, quality 97 | 569 ms | 123 ms | +1.9% | identical |
| M9, quality 95 | 582 ms | 78 ms | +1.5% | identical |
| Monochrom, quality 95 | 484 ms | 77 ms | +1.3% | identical |

## M10-R demosaic: no single-core steps left (`SHAREDLOAD487`)

One thread converted each band's RAW rows to the demosaic's input and copied the finished band back to Java
while the others waited. Now all workers convert the rows, and write the result straight into the Java array.
The arithmetic is untouched. It is a small gain: 770 to 745 ms for a 50 MP frame on the host (medians of six
runs), with the same output.

## Checked

- `QuickPreview487Test`, `QuickPreviewScreen487Test`: order of shots and photos, failures, locking, rotation,
  front camera, the open picture, the mark.
- `StripJpeg487Test`: joined strips decode to the pixels of Android's encoder at both qualities and at sizes that
  do not divide by 16; EXIF can be added; every kind of failure leaves exactly Android's file.
- `StripJpegDeviceTest`: the packaged encoder on an Android 15 emulator in CI.
- `host/shared_load487.cpp`: 648 bands loaded both ways are identical, also under ThreadSanitizer.
- The M9 and M10-R golden renders keep every pin.

**Not measured on the phone yet.** Expected at 50 MP: about 0.9 s less for M10-R and 0.6 s for M9, from the
4.85 timings.
