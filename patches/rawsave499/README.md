# M9Cam 4.99 · M10-R photos saved sooner at 50 MP, and M9 RAWs too

Based on 4.98. Version code 27512. No new switches, no change to any look, exposure or white balance. Every RAW and
every JPEG holds the same bytes as in 4.98, apart from the app's version and the time.

## The RAW file (`RAWSAVE499`)

- **Its samples stay where they are.** The writer used to make the whole DNG in memory, copying the 100 MB of a 50 MP
  photo several times, and then wrote it in small pieces. `DngCreator.around499` makes only what goes around the
  samples, about 1 KB, and the file is written as start, samples, end. The samples go to the file straight from the
  camera's memory. The old way remains for compressed, binned and 10 bit files.
- **M9 RAWs** go through the same writer.
- **The look is worked out meanwhile.** An M10-R RAW carries its look as a table of 1.5 million colours, which one thread
  sampled after the RAW was written. `M10RDngLook.start` now shares it between up to four threads while the RAW is
  written. A failure on any of them reaches the photo as before, and leaves the RAW without the profile.
- **One fingerprint.** The profile's fingerprint covers 18 MB, and was worked out a second time from the same memory to
  check the file. What is read back from the file is the calibration, and that is now compared directly.
- **The review image** inside an M10-R RAW is made beside the JPEG, from the same finished picture.

## The JPEG (`JPEGDETAILS499`)

The details of an M10-R photo (EXIF) used to be added after the JPEG was complete, which writes the whole file a second
time. They are now added to its start while the picture is compressed, as for Monochrom since 4.98
(`JpegDetails499`, shared by both). If that fails, the JPEG is written without them and the old rewrite adds them.

## In the photo's JSON

- `dngWriter499`: `route` is `around_samples` (normally) or `whole_copy`, with `makeMs` and `writeMs`.
- `dngLook499`: `finishMs` is how long the RAW waited for its look, `embedMs` how long adding it took.
- `jpegEncoder487.detailsWritten` is true when the JPEG was written once; `detailsError` says why not.

The saving on the phone has not been measured.

## Checks

- `host/around499.cpp`, on host, ARM64 and under the address and undefined-behaviour sanitizers: thousands of files with
  random tags, put together from their parts, against the file made in one piece; files the short way must refuse.
- `DngAround499Test`: the same for the review image and the perspective edit, including damaged files.
- `M10RDngLookTest`: the shared look against the sampler of 4.98; failures, slow threads and interruptions.
- `M9DngProfileStagingTest`: the fingerprint against a plain calculation of it.
- The golden render compares the look from the app's own colour code for every contrast and saturation it covers.
- `StripJpeg487Test`: the JPEG with its details against the one the rewrite makes, and every fallback.
- `StripJpegDeviceTest`, on an Android emulator with the packaged libraries: the same JPEG and the same RAW both ways.
- 14 deliberate faults in the app code: 13 are noticed by those tests. The other (the constructor of `DngAround499` not
  taking its own copy of the buffer's position) changes nothing, since every reader and the only caller take one too.

    bash patches/rawsave499/host/build.sh SOURCE_TREE OUT g++ && OUT 5000 speed
