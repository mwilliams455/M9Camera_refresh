# M10-R capture diagnostics in 3.96

In M10-R, enable **Settings → Advanced → Diagnostics and comparisons → Save diagnostic files**. Take a photograph in JPEG, DNG, or JPEG + DNG mode. The app exports a JSON file ending in `_M10R_PRIMARY.json` in the shared diagnostics folder, `DCIM/PhotonCamera/Raw`. Its filename and output fields identify the shot, including in a burst. Diagnostics use the same switch and storage access as M9 and Monochrom. A new installation defaults to off.

## Reading the timing file

The schema is `m9cam.m10r.primary_timing.v1`. Durations in `timingMs` are in milliseconds. Missing observations are JSON null. A frame number and RAW timestamp match associate exposure information with the saved frame. Sensor-to-app intervals require a camera that uses the realtime timestamp source. The capture-start callback is also timed on the app clock.

- `admissionToExposureStart` starts when the controller accepts the capture, before autofocus. `admissionToCaptureStartedCallback` measures when the app received Camera2's event.
- `dispatchToAdmission` includes camera-thread scheduling and buffer retries after the app dispatches that frame. Use `dispatchToExposureStart`, `dispatchToControllerGateOpen`, and `dispatchToJpegPublished` to compare capture lag, controller availability and JPEG completion from the same start point. On a continuous run, the drive record also gives the spacing between sensor exposures. A full render buffer can delay the next admission after the controller gate opens.
- `admissionToCaptureReleaseSignal` measures the saver telling the camera host it has handed off the capture.
- `admissionToJpegPublished` ends after the JPEG, including EXIF, is published. `admissionToDngPublished` independently ends when the DNG is published. Output status and errors distinguish a partial save from a successful pair.
- `queueWait`, `render`, `perspectiveCorrection`, `jpegReserve`, `jpegEncodeAndWrite`, `jpegExif`, `jpegPublish`, `dngPrepare`, `dngWrite`, `dngProfile`, and `dngPublish` locate the delay. The render result also contains the existing M10-R stage measurements in `rendererDiagnostics.rendererTiming3E` for JPEG captures. These stage times are part of the overall render duration.

For a device baseline, use the same lens, resolution and save selection. Take one isolated frame at each resolution. To measure queuing, also take two 50 MP shots in quick succession and match each report to its capture.
