# M9Cam 3.82: M9 colour and Monochrom take the 50 MP readout

3.81 got the native code ready for a 50 MP RAW stream. This stage removes what still stopped M9
colour and Monochrom from rendering one, and moves their largest working buffer out of the Java
heap. Output at 12.5 MP is unchanged: the same pixels, the same DNG and JPEG bytes. The 50 MP
stream itself (the existing Quad Bayer setting) is still not switched on or exposed.

## Changes

- **50 MP accepted.** Both renderers rejected a RAW with a long side over 4096. They now accept up
  to `MAX_RAW_LONG_SIDE` (8192), the limit their native cores and M10-R already use. `LONG_SIDE`
  stays 4096, the main camera's design size reported in diagnostics.
- **RGB16 plane in native memory.** The demosaiced RGB16 plane (6 bytes per pixel) came from
  `ByteBuffer.allocateDirect`. On Android that is backed by the app's Java heap (about 512 MB),
  and the memory came back only when the garbage collector ran. It now comes from
  `M9NativeFrameBuffer` (`calloc` in `libm9color`, the same zero-filled bytes). It is freed in
  the core's `finally`, after every OpenCV `Mat` over it has been released. Native code reads it
  exactly as before, through `GetDirectBufferAddress`. Monochrom's optional linear DNG copies the
  plane row by row before that point, so nothing reads it after it is freed.
- **Normalised RAW read in place.** The M9 noise and AMaZE step (`M9ColourTrial1C.reconstruct`)
  copied the normalised RAW `short[]` into native memory (2 bytes per pixel). It now reads the
  array with `GetShortArrayElements` and releases it with `JNI_ABORT`, so the array is never
  written back. Android's runtime hands out the array itself without copying. A runtime that
  copies (such as the desktop JVM in the golden check) gives the same values. The
  reconstruction reads it through a `const` pointer. The `amazeRawCopyMs` diagnostic now times
  the array access.
- **Unused frame helper removed.** `M9ColourTrial1C.prepareFrame` had no caller. It would have
  allocated a 6-byte-per-pixel Java-heap plane.
- **Checklist and CI check for every renderer.** `docs/large-raw-renderers.md` sets out what any
  renderer, including future ones, must do to take the 50 MP readout.
  `scripts/ci/large_raw_check.py` enforces it on the candidate in CI:
  - no size limit below the 50 MP readout that turns a frame away;
  - no direct buffers outside a reviewed allowlist;
  - every native frame buffer closed;
  - every photograph queue reading `RawCaptureBudget`.

  A self-test proves each rule still catches a planted violation. On 3.81 the check reports
  exactly the 4096 limits and Java-heap RGB16 planes this stage removes.
- **Golden render at 50 MP.** Each camera also renders the colour chart from an 8192 x 6144 RAW.
  Those renders are pinned, and every patch must match the 12.5 MP render to within 1 code value.

Java heap used by one M9 colour or Monochrom still render (from the buffer sizes):

| | 12.5 MP | 50 MP |
|---|---|---|
| 3.81 | 100 MB (normalised RAW 25 + RGB16 75) | 400 MB (would not render: 4096 limit) |
| 3.82 | 25 MB (normalised RAW) | 100 MB |

M9's native peak also drops by the removed RAW copy: 25 MB at 12.5 MP and 100 MB at 50 MP.
The desktop JVM cannot show either saving. It keeps direct buffers outside its heap, and it copies
arrays for `GetShortArrayElements`.

## Verification

Run `python3 scripts/ci/prepare_382.py DEST` to reconstruct the app. CI then runs:

- **Golden render.** Every pixel of every M9 colour and Monochrom render:
  - the 14 existing 12.5 MP hashes are unchanged;
  - the 50 MP chart differs from the 12.5 MP chart by at most 0.26 code values for M9 colour and
    0.03 for Monochrom.
- **The 3.81 parity checks against 3.80.** The reconstruction sources they build are unchanged.
- **`large_raw_check.py`**, including its self-test.
- **The regression suites.**
- **The native delta gate.** `libm9color.so` alone differs from 3.64.

Host render times from the golden check (x86, 4 CPUs, Robolectric; not device timings):

| | 12.5 MP | 50 MP |
|---|---|---|
| Monochrom render | 0.7 s | 3.0 s |
| M9 demosaic (variance, phase noise, AMaZE) | 246 ms | 807 ms |
| M9 sharpness | 178 ms | 714 ms |
| M9 colour blocks | 2.5 s | 17.1 s |

The M9 colour-block time on the host is almost all the harness's bitmap stand-in. It copies the
whole bitmap through Java each time a block locks it, so its cost grows with blocks times frame
size. On Android, locking a bitmap does not copy it. Every other stage scales with the frame, by
about 3 to 4 times.

## Still needs a device

- **The 50 MP readout itself:** its timing, and the queue limits under real memory pressure.
- **Pixel-tuned settings at 50 MP.** Sharpening radii, detail scales and the noise model are
  tuned on the 12.5 MP readout.
- **The M9 DNG noise filter.** It stays off above 32 MP, so a 50 MP DNG is written unfiltered.
  Switch it on only after checking it on a 50 MP readout.
- **Monochrom's optional linear DNG.** It is off by default. When on, it keeps a 2-byte-per-pixel
  Java plane (100 MB at 50 MP) until the DNG is written. That fits within the heap, but it could
  move to native memory later.
