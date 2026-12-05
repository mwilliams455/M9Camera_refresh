# M9Cam 3.93: faster 50 MP M9 colour renders, same pictures

Three steps of a 50 MP M9 colour photograph do the same work faster. Every pixel of every JPEG
and DNG, and every byte of the DNG colour profile, is the same as in 3.92.

## Changes

- **AMaZE noise weighting** (`colourtrial1c/phase_noise.cpp`, ROWVEC393 and UNITWEIGHT393).
  In the clean tiles of the noise blend, each pixel's weights and weighted sum were built one
  pixel at a time: one long chain of dependent additions per pixel, which the compiler could
  not spread across vector lanes. 3.93 builds a whole row at a time, so neighbouring pixels are
  computed side by side. Each pixel still adds the same terms in the same order (the native
  library is built without fused multiply-add and without fast math), so each sum is the same
  double. A weight whose excess is exactly 0 is 1 without calling `exp`: `exp(-0.)` is exactly 1.
  Measured on the host with a synthetic 50 MP ISO 400 frame on four threads, median of three
  alternating runs: 3.09 to 3.32 s before, 2.38 to 2.59 s after (about 20 to 22% faster), with
  byte-identical output. The same check at 3 MP with the NDK compiler for arm64 also gives
  byte-identical output. Sidecar: `phaseNoisePerfRevision` is
  `M9PHASENOISE393_ROWVEC_UNITWEIGHT_EXACT`; `amazePhaseNoiseMs` gives the time.
- **RAW fingerprints** (`M9PhotonBoundary2Q`, RAWHASH393). The photon-boundary diagnostic
  computed a SHA-256 of the whole RAW (100 MB at 50 MP) five times per photograph, three of them
  before the render starts. The fingerprints are written only to the diagnostic sidecar, so
  with diagnostics off they are now skipped. With diagnostics on they are computed as before,
  but the digest reads the RAW buffer directly instead of copying it through a 64 KB Java array:
  same bytes, same SHA-256. The trace is still kept with diagnostics off, because it carries the
  path of the unfiltered sensor DNG that is published after the photograph. The sidecar records
  `rawHashRevision` and `rawHashes` (`diagnostics_on` or `skipped_diagnostics_off`).
- **DNG colour profile** (`M9DngProfile`, PROFILEPAR393). The profile's look table has 180 x
  65 x 129 cells. Each cell depends only on its own coordinates and on the tone fit made before
  it, so the 129 value planes are now built on up to four threads, each writing its cells at the
  offsets the single-threaded loop used. Same floats, same bytes, same profile digest. Measured on
  the host (four cores): 520 to 580 ms before, 250 to 290 ms after. The profile report records
  `lookRevision` and `lookWorkers` beside `generationElapsedMs`.

## Unchanged

- Every JPEG, DNG and DNG colour profile: the golden render's pixel hashes at 12.5 and 50 MP are
  the same as in 3.92.
- Monochrom and M10-R renders: they do not use the noise weighting. The RAW fingerprints and the
  DNG profile change only their timing.
- The unfiltered sensor DNG's own checks (`M9DngRawPair`), which guard what is published.

## Verification

Run `python3 scripts/ci/prepare_393.py DEST` to reconstruct the app.

- Golden render: the M9 colour, Monochrom and M10-R charts at 12.5 and 50 MP give the same pixel
  hashes as 3.92.
- `M9RawHashDiagnosticTest` (3): a fingerprint is the same SHA-256 as the 3.92 block copy for
  direct and heap buffers, and leaves the caller's position and limit alone; with diagnostics on
  every handoff is fingerprinted; with diagnostics off none is, and the sensor DNG path is kept.
- `M9DngProfileParallelLookTest` (3): tone and look hashes for three matrices, gains, curves and
  saturation banks equal those of the 3.92 code; 1, 2, 3, 4, 7 and 16 threads build the same
  table; the helper threads are joined.
- `M9DngProfileStagingTest` passes unchanged.

## Still needs a device

- A 50 MP M9 colour photograph: `amazePhaseNoiseMs` in the sidecar should drop from about 1.5 s
  to about 1.2 s, and the profile's `generationElapsedMs` should drop by about half.
- With diagnostics off, the shutter-to-render time should drop by the three fingerprints taken
  before the render (about 0.4 s at 50 MP).
