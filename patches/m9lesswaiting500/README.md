# M9Cam 5.00 · M9 photos are ready sooner

Based on 4.99. Version code 27513. No new switches, no change to any look, exposure or white balance. Every photo holds
the same bytes as in 4.99, apart from the app's version and the time.

## The JPEG is written once (`M9WRITEONCE500`)

- **Its details from the start.** The details of an M9 photo (EXIF) used to be added after the JPEG was complete, which
  writes the whole file a second time. They are now added to its start while the picture is compressed, as for
  Monochrom since 4.98 and the M10-R since 4.99 (`JpegDetails499`). A photo that Android's own encoder has to save, or
  whose details cannot be added this way, gets them afterwards, as before.
- **Nothing is read back.** Before the details were added, the whole file was read for the photo's shutter record, for
  every photo and also with diagnostic files off. There is no such file any more.
- **The gallery entry** is reserved while the picture is compressed, and the finished picture's memory is given back on
  another thread.

## Work done while cores are free (`M9AHEAD500`)

- **The light meter's check.** The native code that shrinks the picture for the meter is first compared with this phone's
  OpenCV, once per start of the app (4.92). The first photo waited for that. It now runs on a thread of its own while
  the light is estimated. A photo that arrives first waits for the answer, and a check that fails is left to the photo.
- **The two estimates of the light** (the lamp white and the M9's own) both only read the RAW. They ran one after the
  other and now run at the same time.

## In the photo's JSON

- `jpegExifWrittenWithPhoto500` is true when the JPEG was written once. `jpegRecycleElapsedMs` is gone.
- `m9SceneWhite426.estimatesSideBySide500`.
- `processorUse500` (new): for each step of the render, how long it took (`elapsedMs`), the processor time of the whole
  app meanwhile (`busyMs`, of which `systemMs` in the system) and the memory pages it touched for the first time
  (`newPages`). It only reads the system's counters and decides nothing.

The saving on the phone has not been measured.

## Tried and left out

- **Scaling and metering inside the noise step**, so that the 300 MB picture is not read twice more: exact, but only 8 to
  28 ms of 600 to 630 ms on the build computer.
- **AMaZE's green loop in vectors**: exact, 5 % fewer instructions, and no time saved that could be measured.

## Checks

- `M9WriteOnce500Test`: the file against the one that adding the details later gives; damaged starts, failed entries,
  full storage, a crash while writing and a failed publication.
- `M9Ahead500Test`: the photo's white against the two estimates made one after the other; interruptions and failures; the
  check starts before the photo's white; the record's counters.
- `M9SharedJpegTest`, on an Android emulator with the packaged libraries: the same photo both ways through MediaStore.
- The golden render: the meter's check answers on its own thread with the real library, every step is in the record, and
  every pixel is that of 4.99.
- 13 deliberate faults in the app code: all are noticed by those tests.
