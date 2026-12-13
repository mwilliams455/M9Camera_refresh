# M9Cam 4.41 · Viewfinder blur

Adapt [PhotonCamera 76d0ee1](https://github.com/eszdman/PhotonCamera/commit/76d0ee1c41d157e8d9e4b8ce4471e2b143c57840)
to the M9, Monochrom and M10-R viewfinders. All three use the same sizing
function for both temporary blur textures. It rounds each surface dimension
to one eighth and clamps the result to at least one pixel.

For a 1440 × 3200 surface, each target changes from 360 × 800 to 180 × 400.
Together the two RGBA8 targets use 576,000 bytes of pixel data, down from
2,304,000 bytes before driver overhead. The benefit applies when edge or
panel blur is active. It does not predict the change in overall frame time.

The sharp pass, blur radius in screen pixels, texture filtering, saved image
processing, capture resolution and 4.40 lens switching are unchanged.

## Verification

Four unit tests cover common displays, odd sizes, tiny surfaces and RGBA8
storage. On a phone, compare 4.40 and 4.41 while panning past high-contrast
details with the blurred controls visible. Check edges and panels for
shimmer, dark seams or blockiness. Repeat with each renderer and rotate
between portrait and landscape. Confirm that the central image stays sharp.
