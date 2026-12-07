# M10-R colour and shutter timing in 4.08

Large colour tiles precompute all 65,536 input scaling values and 16,384 tone values with the existing arithmetic. The four workers read the same 640 KiB tables for that tile. Both M10-R colour libraries use this path. Tiles under 65,536 pixels and calls without enough memory evaluate the original formulas directly.

With **Save diagnostic files** on, a normal M10-R still records the elapsed-realtime clock immediately before the successful Camera2 burst submission. The per-shot `_M10R_PRIMARY.json` includes these millisecond intervals in `timingMs`.

| Field | Interval |
| --- | --- |
| `dispatchToStillRequestSubmit` | App shutter dispatch to Camera2 submission |
| `handlerToStillRequestSubmit` | Still handler entry to Camera2 submission |
| `stillRequestSubmitToExposureStart` | Camera2 submission to sensor exposure start |
| `stillRequestSubmitToCaptureStartedCallback` | Camera2 submission to the matched capture-start callback on the app clock |

The exposure interval requires a matching RAW and sensor timestamp in the realtime clock domain. Unavailable intervals are JSON null. The colour duration is in `rendererDiagnostics.rendererTiming3E.stages.nativeColourAndTone.elapsedMs`. End-to-end capture, controller availability, JPEG publication and DNG publication retain their existing fields.

The existing native colour fixtures compare output pixels and deterministic counters for the standard and saturation JNI paths. The installer check verifies the executable section of each changed colour library against the fresh NDK build on both ARM architectures.
