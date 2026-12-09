# Sharpening on all cores in 4.10

M9 colour photographs are now sharpened on all eight cores instead of one. Every pixel of every
JPEG, and every sharpening statistic in the sidecar, is the same as in 4.09. Only the time
changes. Monochrom, M10-R, DNGs, exposure and colour are untouched.

## Why

Sharpening is the Leica M9 firmware kernel added in 2.28 (SHARPNESSMENU1A). It runs on the
render path after metering and before colour preparation. Every other large step of the M9
colour render already splits the frame across eight workers, but this one works through the
frame a row at a time on one thread. The library that holds it, `libm9sharpness`, ships as
the accepted binary built from `m9_sharpness.cpp` and is never rebuilt.

From the phone's sidecars (`sharpness.elapsedMs`):

| Photo | Sharpening |
| --- | --- |
| 12.5 MP, 4.09, 7 December 18:04 and 18:27 | 0.16 s, 0.15 s |
| 50 MP, 3.90, 3.93 and 4.09 | 0.47 s, 0.60 s, 0.87 s |

## What changes

- `app/src/main/cpp/m9sharp410.inc` holds the same kernel, run by a worker team. It is compiled
  into `libm9color`, the library that is rebuilt from source and that the native gates allow to
  change since 3.81.
- The frame's sharpened rows are split into 64-row bands. Up to eight workers claim bands one
  at a time, so a worker held up by the viewfinder or another thread simply takes fewer bands.
- The single-thread kernel reads each row's green before it writes that row, so every green
  value it reads is the original. Before any worker starts, the row above and the row below
  each band are converted to 14-bit green and kept. A band therefore never reads a row that
  another band has written, and every calculation sees the same inputs as before.
- The residual coefficients are tabulated once per photo from the same firmware bank and mode
  table (`m9_sharpness_bank.h`). The table equals `m9_sharp_coeff` for every residual the
  kernel can ask for. The per-pixel arithmetic, including the 64-bit ratio rounding, is
  unchanged.
- Pixels considered, pixels changed, pixels limited by headroom and the largest correction
  are summed, or for the largest correction maximised, over bands. They match 4.09's values.
- `M9SharpnessStage` calls the new kernel. `libm9sharpness` stays in the APK, unchanged, but is
  no longer loaded. The sidecar's `sharpness` block adds `parallelRevision` (`SHARPPAR410`),
  `workers`, `bands` and `bandRows`. `scratchBytes` now counts the kept band rows and the
  workers' row buffers: 0.94 MiB at 12.5 MP and 3.4 MiB at 50 MP.
- Every allocation happens before the first write. If one fails, the frame is untouched and the
  render reports the failure as 4.09 did. If a worker thread cannot start, the others take its
  bands.

## Evidence

`host/sharp_parity410.cpp` builds the 4.09 kernel (`m9_sharp_rgb` from `m9_sharpness.cpp`) and
the new one from the same tree and compares them:

- nine colour fixtures (random colour, neutral noise, black, flat, white, warm skin, blue,
  leaf and a hard edge) for all 13 ISO slots and 5 levels, with 1, 3 and 8 workers;
- 78 frame sizes around the 18-pixel border and the 64-row band, from 1×1 to 200×166, with 1,
  2, 8 and 16 workers;
- invalid slots, levels, worker counts and a missing statistics array, which leave the frame
  untouched;
- photograph-like 12.5 MP and 50 MP frames (shading, edges, fine texture, noise, a clipped
  highlight and a dark band) at four slot and level pairs.

All 2,081 checks give identical samples and statistics on x86 (GCC 13) and on arm64 (GCC 13 under
qemu). During development the arm64 check also passed when built with clang.

The 4.10 native libraries build with the app's NDK for arm64-v8a and armeabi-v7a, and both export
the new entry point.

On the 4-vCPU build machine, with 8 workers:

| Frame | 4.09, one thread | 4.10 |
| --- | --- | --- |
| 12.5 MP | 164–176 ms | 57–68 ms |
| 50 MP | 660–692 ms | 266–325 ms |

The phone has eight cores, so the gain there should be larger. I expect 50 MP sharpening to take
roughly 0.15–0.25 s instead of 0.6–0.9 s, but that is an estimate. A 50 MP sidecar from 4.10
will show it as `sharpness.elapsedMs`, with `sharpness.workers` at 8.

## Tests

- `verify-m9cam-current.yml` runs `host/sharp_parity410.cpp` on x86 and arm64 (qemu) when the
  current version is 4.10 or later.
- The golden render pins the M9 colour output, including sharpening Off, Standard and High at
  12.5 MP and 50 MP. Its expected hashes are unchanged.
- The native delta gate still allows only `libm9color.so` to differ from 3.64. `libm9sharpness`
  remains the accepted binary.

## Limits

Only M9 colour sharpening changes. With sharpening Off nothing runs, as before. Monochrom uses
its own sharpening and M10-R has none of this kernel; neither changes.
