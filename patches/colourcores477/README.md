# M9 colour step on free cores in 4.77

The M9 colour step (the block colour render that turns the prepared camera colours into the
JPEG's pixels) now hands its rows to whichever core is free, and writes rotated pixels in
contiguous runs. Every pixel of every JPEG, and every colour statistic in the sidecar, is the
same as in 4.76. Only the time changes. Monochrom, M10-R, DNGs, exposure, white balance and
the look are untouched. 4.76's GPU noise filter setting is kept as it was.

## Why

From the 4.75 50 MP sidecars (ISO 800), the colour step takes 1.06 to 1.17 s of a 7.1 to 7.4 s
render. It runs in 16 blocks of 384 rows. In each block, 8 workers each took one fixed equal
slice of rows, rendered it, then wrote it into the photo's bitmap:

| From the sidecar | 4.75 photos |
| --- | --- |
| Rendering work, all workers (`nativeColorTaskElapsedMsSum`) | 5.3 to 5.9 s |
| Writing into the bitmap (`nativeColorOrientationElapsedMsSum`) | 1.4 to 1.6 s |
| Wall time (`nativeColorWorkerWallElapsedMsSum`) | 1.06 to 1.17 s |

That is 6.7 to 7.5 s of work in about 1.1 s on 8 workers, about 80% use of the cores. Two
things cost time:

- A block ends only when its slowest worker ends. A worker on a slower or busier core holds up
  the other seven.
- At 90 and 270 degrees each source row is a column of the photo, so the writer put each pixel
  a whole bitmap row (24 KB at 50 MP) away from the last. That is a fifth of the work.

## What changes

All in `app/src/main/cpp/m9color_jni.cpp`, `renderBlockParallelDirectBitmap` (the shipped
colour path, `M9ColourTrial1C.renderBitmap`, calls it for every block):

- `colourRenderClaimedRows477`: workers take the next 16 rows from a shared counter until the
  block is done. `renderStripScalar` reads only the rows it renders (pixel pairs within a
  row, no neighbouring rows), so which worker renders which rows cannot change a pixel. Each
  worker adds its rows' even, edge and near-white counts, which sum to the same totals.
- `writeCompletedRowsTiled477`: the same destinations and values as
  `writeCompletedSubrangeToBitmap`. At 90 and 270 degrees it goes column by column through the
  16 rows, so each bitmap row receives 16 neighbouring pixels at once. 0 and 180 degrees are
  already contiguous and use the original writer.
- Blocks, block size, worker count and sidecar fields are unchanged. The int[] fallback path
  and the disabled persistent path are untouched.

Version 1.95's persistent full-frame colour scheduler changed colours and was rolled back in
1.96. This change keeps 4.76's blocks and only reassigns rows inside a block, and the checks
below compare every byte.

## Sidecar

`colourCores477` names the loop (`COLOURCORES477_rows16_claimed_tiled_rotated_writes`). The
existing timing fields keep their meaning, so they compare directly with 4.75 and 4.76:
`nativeColorWorkerWallElapsedMsSum` (wall) and `nativeColorOrientationElapsedMsSum` (writes).

## Expected time

On this container's 4 cores, a synthetic 50 MP frame at 90 degrees:

| Loop | 4 workers | 8 workers |
| --- | --- | --- |
| 4.76 | 574 ms (writes 539 ms of work) | 682 ms |
| 4.77 | 448 ms (writes 114 ms of work) | 495 ms |

Not yet measured on the phone. On the phone the colour step is already at about 80% use of
the cores, so the expected saving is about 0.3 to 0.35 s per 50 MP photo, out of a 7 s
render, and less at 12 MP. The phone may differ.

## Checks

- `host/colour_parity477.cpp`: 4.76's worker loop, copied, against 4.77's, on the same
  threads. 156 cases: rotations 0, 90, 180, 270, -90 and 450; odd and even widths; padded
  bitmap rows; block heights 1, 7, 15, 16, 17, 33 and 384; 1, 2, 3, 8 and 16 workers; seven
  colour settings (sky chroma modes 0, 8, 9 and 10, prepared colour, golden browns, oranges,
  yellow lift); and 12 MP frames. `--full` adds two 50 MP frames. Every bitmap byte and the
  even, edge and near-white totals must match, and every pixel must be written. Run on x86
  (158 cases with `--full`) and on ARM64 under qemu (156 cases): all pass. Three deliberate
  breaks (one skipped row, one misplaced pixel at 270 degrees, one statistic overwritten
  instead of added) each fail it.
- The golden render: all 30 pinned renders unchanged.
- `patches/exactperf1a/package.py`: both ABIs' `libm9color` export `m9_colour_cores477`, and
  the app code carries the sidecar marker.
