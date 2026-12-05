# M9Cam 3.89: correct lens shading across the whole 50 MP DNG

A 50 MP M9 photograph (8192 x 6144, ISO 80) saved its JPEG and DNG, but in Lightroom the DNG
had a seam through the middle of the frame: the top-left quarter of the sensor (the top-right
quarter of the portrait picture) was bright, and the other three quarters were darker towards
the edges. A white door came out white on one side of the line and grey-green on the other.

The DNG carries the camera's lens-shading map as GainMap opcodes. A DNG reader spreads the map
over the whole image and corrects only inside the opcode's area. The area was the active array
as Android reports it: 0,0 to 4096 x 3072. With the module that unlocks the 50 MP stream, the
camera reports that size for an 8192 x 6144 RAW, so the corners and edges of three quarters of
the frame (where the map lifts the light by 2 to 5 times) were left uncorrected. The JPEG was
not affected: the renderers spread the map over the whole RAW themselves (all 50,331,648 sites in
this photograph's report).

## Changes

- **`DngGainMapArea`** gives the area in the DNG's own pixels. A RAW exactly 2, 3 or 4 times the
  active array in both directions is the sensor's full, unbinned readout of that array, so the
  map covers the whole image. Every other RAW, including frames cropped for digital zoom, keeps
  the area it had before.
- **`DngCreator`** uses it for every DNG: M9 colour, Monochrom and M10-R.
- **Large-RAW checklist rule 11** (`docs/large-raw-renderers.md`, `scripts/ci/large_raw_check.py`):
  a file that writes a DNG lens-shading map takes its area from `DngGainMapArea.of`. 3.88's
  writer fails this check.

## Unchanged

- 12.5 MP DNGs: the same area, byte for byte. The map itself, the Bayer phase of each channel's
  opcode and the native DNG writer are unchanged.
- JPEGs: the renderers are not touched; the golden render's pinned hashes are unchanged.
- Speed and memory.

## Verification

Run `python3 scripts/ci/prepare_389.py DEST` to reconstruct the app.

- `DngGainMapAreaTest`: a RAW the size of the active array keeps its area, with an offset active
  array too; 8192 x 6144 from a 4096 x 3072 active array is covered whole, and so are 3 and 4
  times readouts and an offset active array; sizes that are not an exact readout keep their area;
  digital-zoom crops keep their area.
- Large-RAW check: rule 11 passes, and fails on 3.88.

## Still needs a device

- A 50 MP DNG in Lightroom: evenly corrected, no seam, and the same shading as a 12.5 MP DNG of
  the same scene.
