# M9Cam 4.37 · M10-R lens shading at digital zoom

Built on 4.36 camera resume. This adapts
[PhotonCamera 813c703](https://github.com/eszdman/PhotonCamera/commit/813c703b67c32c8ba753b2c70ca82ab8da8dfb98)
to the M10-R single-frame path.

## Scope

M10-R copies a tight RAW crop before rendering. The previous renderer spread the
full sensor grid across that crop, and the DNG gain opcodes used sensor-relative
bounds that could lie beyond the stored image. The other cameras keep a full RAW
at this point and are unchanged.

M10RShading437 reads the actual copied rectangle, including RAW10 alignment, and
the full readout dimensions from the frame. It accounts for pre-correction bounds,
optical black, maximum-resolution mode and binned sensor metadata. It resamples
the four Camera2 planes once, at the original grid resolution. Native and Java
normalization and the small DNG review use that grid and its peak gain. The DNG
writer receives the same grid and a local rectangle covering the stored RAW.
No RAW samples, native binaries, UI, metering policy or colour profiles are edited.
Full frames bypass resampling. Missing calibration or invalid crop geometry gives
unity correction for a crop. Diagnostic JSON records lensShadingCrop437.

Bilinear resampling on a finite grid approximates the full-frame shading field
between grid points. A JPEG rendered from a cropped mosaic also has different
demosaic boundaries from a full-frame JPEG cropped after processing.

## Verification

Ten Robolectric cases cover 1x, fractional and integer zoom, off-centre and
top-left crops, doubled and maximum-resolution readouts, optical borders, edge
clamping, missing calibration, invalid geometry, and the DNG-only handoff.
Keep the existing full-frame golden hashes and installer checks.

On a device, use M10-R with RAW + JPEG on one lens. Keep exposure and white
balance fixed and shoot an evenly lit wall at 1x, 1.5x and 2x digital zoom.
Compare the zoomed edges with the same area in the 1x photo. Inspect the DNG
in a RAW editor for seams and repeat with DNG only to check the embedded preview.
