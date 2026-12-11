# M9 lamp white: measured M9 fade and brightness guard (4.20)

This stage changes how the **M9 lamp white (test)** switch from 4.19 decides how much lamp warmth to keep. Everything else about the switch is unchanged: it is off by default, it only acts with auto white balance, and with it off M9 photos, their DNGs and the live view are computed exactly as in 4.19 and 4.18.

## What changed

- **The fade follows a real M9.** 4.19 borrowed the tungsten guard's ramp: full warmth at 3200 K, none at 4500 K and above. 4.20 uses the M9's own auto white behaviour, measured on 11 real M9 DNG and JPEG pairs (below). The M9 left about half of the difference between the light and 6250 K (160 mired) uncorrected. The weight is that leftover over the leftover that matches the real M9 tungsten chart's warmth (50 mired):
  `weight = clamp(0.51 × (1e6 / CCT − 160) / 50, 0, 1)`.
  That is full warmth at about 3875 K and below, fading smoothly to none at 6250 K and above.
- **Bright scenes keep the phone's white.** In two of the 11 M9 photos a sunlit brick wall filled most of the frame, and the grey search read the light as 2980 K and 4136 K, as if it were lamp light. The M9 itself was not fooled. 4.20 multiplies the weight by a scene-brightness guard: 1 at or below EV 8, smoothly to 0 at EV 10. Lamp-lit rooms sit well below EV 8 (the user's room photos: EV 2–5) and the 11 M9 daylight photos at EV 9.8–12.9.
- **Scene brightness** is the exposure value from the capture's aperture, exposure time and sensitivity, corrected by how far the frame's median level sits from a mid grey: `EV100 = log2(N²/t) − log2(ISO/100) + log2(level / (10/78))`. The photo uses the median green of the estimator's grid (clipped superpixels count as full scale); the live view uses the median decoded sensor green of its readback, smoothed with the white estimate. If the aperture isn't reported, the lens's first listed aperture is used. If the brightness can't be worked out, the phone's white is kept.
- **New fallback reasons:** `bright_scene_phone_white` and `brightness_unavailable`. The sidecar's `m9LampWhite419` audit now also records `colourWeight`, `brightnessWeight`, `sceneEv100`, `level` and the fade constants under `m9Fade`.

## The M9 measurement

For each photo the light was estimated from the M9 RAW with the same grey search, the M9's chosen white was read from the DNG's AsShotNeutral, and the leftover cast was measured on the JPEG's own near-grey surfaces. All 11 were taken on 29 January 2012 between 15:47 and 16:19, auto white balance.

| Light (from RAW) | M9's white | Leftover | JPEG greys |
|---|---|---|---|
| 2980 K (brick wall) | 4561 K | +116 mired | a* +10.1, b* +25.3 |
| 4136 K (brick wall) | 6349 K | +84 mired | a* +1.8, b* +17.0 |
| 5016 K | 5613 K | +21 mired | a* −1.6, b* +6.5 |
| 5152 K | 5192 K | +2 mired | a* −1.6, b* +0.7 |
| 6327 K | 5935 K | −10 mired | a* −2.9, b* +0.6 |
| 6523 K | 7024 K | +11 mired | a* −0.8, b* +3.9 |
| 6541 K | 7181 K | +14 mired | a* −0.7, b* +4.3 |
| 8380 K | 7231 K | −19 mired | a* −0.2, b* −3.6 |
| 8476 K | 7564 K | −14 mired | a* −0.9, b* −2.4 |
| 8597 K | 7205 K | −22 mired | a* −1.2, b* −4.1 |
| 10731 K | 6994 K | −50 mired | a* −0.3, b* −15.3 |

Without the two brick photos, the M9's white in mired = 0.491 × light + 81.4 (residual 11 mired). Leaving one photo out at a time, the slope stays between 0.38 and 0.61 and the neutral point between 6070 and 6540 K. A leftover of about 50 mired gives mid greys of about a* +2.5, b* +10.4, matching the real M9 tungsten chart's greys (b* about +10).

Shade (above 6250 K) is left to the phone's white. The M9 left shade bluish, but copying that risks misreading scenes full of blue sky or blue walls.

## What the tests showed, and what they can't show

- **The user's three room RAWs** (EV 2.1–2.4, estimates 3240–3377 K) still get full weight. Their whites' distance from the real M9 lamp-light grey changes by 0.1 or less (06:38: 2.5 → 2.5, 08:17: 2.1 → 2.0, 08:22: 2.5 → 2.6).
- **A 10:15 mixed-light photo** (estimate 4503 K, about EV 5) now gets about 63% of the lamp warmth, so greys at about a* +2.8, b* +6.3. 4.19 gave none.
- **The M9 daylight photos** all sit above EV 9.8, so the guard removes most or all of the warmth there whatever the estimate.
- **Not tested:** a phone photo of a sunlit brick or sand scene; bright window-lit rooms between EV 6 and 10, where the guard is partly on; the live-view brightness on a device; other lamps and rooms. The scene EV depends on the phone reporting its sensitivity accurately (about ±1 EV between phones). The fade comes from 9 photos taken with one camera on one afternoon, so its strength is approximate.
- **Not changed:** the estimator, the keep ratio, the fallback distance, golden browns, the tungsten guard, and orange (both real M9 charts render orange more yellow than the app; that is not part of this stage).

## Regression coverage

`M9LampWhite419Test` (12 tests) now also checks that:

- the weight follows the measured fade (full at 3875 K and below, none at 6250 K and above, monotonic in between);
- the brightness guard is full at EV 8, zero at EV 10 and smooth in between;
- a warm estimate in a sunlit scene keeps the phone's white, an unknown brightness keeps it too, and EV 9 gives half weight;
- the sampler's level is the median of the grid, with clipped superpixels counted as full scale;
- the photo stage records the scene EV and reason for dim, sunlit and unreported exposures;
- the live view smooths the level with the white.

The golden renders run with the switch off and must stay pixel-identical to 4.19.
