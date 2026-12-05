# M9Cam 3.81 large-RAW memory work

This stage gets M9, Monochrom and M10-R ready for a 50 MP RAW stream. Every change keeps output identical: the same pixels and the same DNG and JPEG bytes. The aims are a lower memory peak and fewer full-frame copies. The 50 MP stream itself (the existing Quad Bayer setting) is not switched on or exposed here.

## Changes

- **M10-R AMaZE input window.** `amaze1a/session.h` used to convert the whole frame to float before the first band (4 bytes per pixel). AMaZE reads only rows `top-16` to `bottom+16` of a 256-row band, so the session now converts one band window and moves the 32 shared rows forward. Each row is still converted once, with the same expression. Rows outside the window are null, so a read outside the proven range would fault rather than pass silently.
- **M10-R RAW preparation in place.** The camera frame is a direct buffer, and `M10RExposureRaw1E` used to copy it into a new `byte[]` before native preparation (2 bytes per pixel). The new `prepareDirect` reads the direct buffer through the same native body.
- **M10-R finished bitmap freed earlier.** It is freed once the JPEG and the DNG review are made, before the uncompressed DNG is written (4 bytes per pixel). `M10RRawSaveTest` checks this order.
- **M9 AMaZE input window and noise planes** (`libm9color.so`). `trial_reconstruct_perf` uses the same band window. The `M9ColourTrial1C` JNI frees the variance and censored planes (5 bytes per pixel) once the noise blend has used them. `trial_reconstruct_perf` keeps its signature, so the 3.50 SIMD parity harness and the golden render still exercise it.
- **Capture budget for every renderer.** `RawCaptureBudget` is set from the RAW reader that is actually configured, and the existing queues read it:
  - `M9PrimaryRenderQueue` covers M9 and M10-R; `MonoSaveQueue` covers Monochrom.
  - Streams up to 16.8 MP keep 3.80's limits exactly: three photographs in flight, and the DNG stage holds one RAW writing and one waiting.
  - Larger streams allow two photographs in flight, and a large RAW is never queued behind another DNG.
  - A later renderer that admits through either queue inherits the same budget.

## Verification

Run `python3 scripts/ci/prepare_381.py DEST` to reconstruct the app. CI then runs:

- `host/amaze_window_parity381.py`, `host/prep_direct_parity381.py` and `host/m9_window_parity381.py`. Each builds the 3.80 and 3.81 sources and requires identical output bytes:
  - **builds:** x86 SSE2, x86 scalar or portable vector, and arm64 under qemu. The arm64 M9 build compiles AMaZE with clang, as the phone does.
  - **frames:** all four CFAs and every band tail, from 64×64 up to 12.5 MP and 50 MP.
  - **paths:** the photographic and meter paths.
- `RawCaptureBudgetTest`, plus the existing suites.
- The golden render of M9 colour and Monochrom, every pixel.
- The native delta gate now expects `libm9color.so` alone to differ from 3.64.

Host measurements (x86, 4 workers, peak resident memory from VmHWM). qemu timings are not device timings, so none are quoted here:

| | 3.80 peak | 3.81 peak | 3.80 → 3.81 time |
|---|---|---|---|
| M10-R AMaZE, 12.5 MP | 106 MiB | 63 MiB | 346 → 304 ms |
| M10-R AMaZE, 50 MP | 347 MiB | 165 MiB | 1309 → 1161 ms |
| M10-R RAW preparation, 12.5 MP | +24 MiB Java copy | none | 81 → 50 ms (median of 12) |
| M10-R RAW preparation, 50 MP | +96 MiB Java copy | none | 365 → 208 ms |
| M9 reconstruction, 12.5 MP | 268 MiB | 223 MiB | 198 → 201 ms (median of 15; quartiles 189–211 and 189–212) |
| M9 reconstruction, 50 MP | 1037 MiB | 835 MiB | 793 → 749 ms (median of 9) |

M9 reconstruction time is band conversion plus AMaZE plus quantisation, measured through the same route as the app; phase noise is unchanged code and is left out. At 12.5 MP the difference is within the run-to-run spread. The conversion step on its own costs about 1 ms more at 12.5 MP (7.5 → 8.4 ms) and about 5 ms more at 50 MP (28.5 → 33.9 ms), and the cost is spread evenly across the bands. The per-pixel work is the same, and a ring of rows (no row moves) and other OpenMP schedules did not change it. The likely cause is that each band's conversion now runs straight after the previous band's AMaZE and quantisation and shares the cache with their traffic.

The arm64 parity builds use the GCC cross compiler, and under qemu they show the direct RAW preparation route slower than the copy route. The phone builds this library with NDK clang at -O3. Compiled that way (NDK 27, aarch64, API 26), the 3.80 and 3.81 per-pixel worker loops are the same instructions except for one load offset, because the source pointer is now a local. On the phone the direct route therefore runs the same loop without the Java copy.

Still needs a device: the 50 MP readout itself and its timing; the queue limits under real memory pressure; and M9 and Monochrom's full-frame RGB16 working buffers, which banding would shrink further.
