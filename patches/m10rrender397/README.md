# M10-R still rendering in 3.97

The reference is 3.96 with M10-R diagnostics enabled. The acceptance criterion is zero differing pixel components when the same RAW, metadata, settings and orientation are rendered by both versions.

## RAW reconstruction

Input conversion reuses the two Bayer divisors for each row. The output packer reads the three reconstructed rows directly and rounds once at the same half-integer thresholds as the 3.96 RGB16 conversion. The renderer also skips clearing the three output planes before a band whose tiles overwrite its entire consumed interior. On arm64, Clang can process four independent columns together in ten interpolation loops. Each loop documents its inputs and outputs. Floating-point operation order within each pixel, border handling and the exposure meter sample coordinates are retained.

## Colour processing

At standard saturation, the photographic path applies CC1 before the DG table. Its three 14-bit input codes can each be mapped directly to the final channel byte before tone calibration. For a tile of at least 16,384 pixels, check every reachable DG entry is in range and build a byte table with the existing double division and rounding. In this case all pixels are in gamut and the two diagnostic totals can be accumulated once per worker. Other saturation settings, colour matrix orderings, shorter tiles and out-of-range DG tables use the existing per-pixel calculation.

## Verification

After reconstructing the sources with `python3 scripts/ci/prepare_397.py DEST`, compare both versions using the production JNI entry points:

```sh
python3 patches/m10rrender397/host/m10r_native_parity.py DEST/PhotonCamera_396 DEST/PhotonCamera_397
```

For a phone comparison, enable **Save diagnostic files** in M10-R and use the same lens, resolution, JPEG settings and DNG save selection as the 3.96 baseline. The per-shot `_M10R_PRIMARY.json` records the two stages under `rendererDiagnostics.rendererTiming3E.stages.amazeBandReconstruction` and `nativeColourAndTone`. The end-to-end JPEG and DNG timings are `timingMs.dispatchToJpegPublished` and `timingMs.dispatchToDngPublished`.
