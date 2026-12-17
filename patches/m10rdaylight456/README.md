# M10-R Auto white balance test 4.56

This experiment runs in the live preview and on the bound RAW grid of each captured photo. It retains 4.55's handling of manual controls, dim light, display stabilisation and invalid measurements. The exposure interpolation and shade limits are app heuristics. They do not establish Leica firmware behaviour in unmeasured scenes.

## Daylight

Between the existing exposure intervals (about EV100 11.55 to 12.49), test the centre control and nearby values at ±1/12 and ±1/6 EV. Clip the probes to the measured boundaries and skip duplicate controls. Each probe runs both search starts and the IR range check. Only the centre can supply a white. Reject inconsistent results, weak measured support, warm solutions and a total neutral ratio spread over 1/32 stop in either channel. An adjacent two-bin cycle can pass only if both starts enter the same pair and choose the same measured result, with strong support, at most 65 K separation and at most 1/64 stop gain change. An invalid centre or failed probe leaves the existing fallback in charge.

## Shade

On corrected grids, allow a small response even with high selector support when a tightly clustered, evenly lit, textured surface covers all four quadrants. Check colour direction, coverage, clipping, contrast and the camera's calibrated chromaticity. Cap the new contribution at 1/16 stop per channel and use the stronger of it and the ordinary 4.55 response. Never add both. Ignore the new proposal on RAW without a shading map.

## Diagnostics

The photo decision records daylight456 when the exposure lies inside the gap. The displayed transform carries its own grid456 snapshot when a recent grid exists. Compare the sampled timestamp and EV, candidate ratios, rejection, displayed ratios and the still decision independently. The shade455 report includes policy456 and the input and proposed white when available. An applied correction also records its effective white. The diagnostic snapshot cannot vote on later frames or stills.

Test a static scene, a pan between shade and bright buildings, a textured neutral in shade with and without a colourful object, a flat field, indoor mixed lighting and a lens change. Verify both preview stability and photo agreement on hardware.
