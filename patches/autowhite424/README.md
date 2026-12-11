# M9 auto white test (4.24)

An optional switch in the M9 image settings, **M9 auto white (test)**, off by default. With it off, M9 photos, DNGs and the live view are computed exactly as in 4.23.

With it on and white balance set to auto, the white is chosen the way a real M9's own auto white balance chooses it (firmware 1.216, routine 0xab7bc). The phone's auto white is used only to translate the scene into M9 terms. If lamp white (4.19/4.20) is also on, this switch replaces it. Presets and Kelvin values are not affected.

## How it works

1. **Blocks.** The frame is split into 30 × 20 blocks, and each block's mean camera RGB is taken:
   - **Photo:** from the RAW, on the same grid and lens shading as the 4.19 lamp white. Clipped values are capped at white.
   - **Live view:** from the analysed preview tile, mapped back through the preview's curves and colour transform.
2. **Into M9 terms.** Each block is converted from the phone's camera RGB to the M9's camera RGB at the light the phone's auto white measured:
   - The conversion is the M9 DNG matrix, interpolated in mired between 2856 K and 6504 K, times the inverse of the phone's own calibration at that light.
   - With phone tint correction (4.22) on, the learned lean is removed first, so the M9 logic doesn't see the phone's calibration tint as part of the scene.
3. **The M9 estimator, unchanged.** Every table comes from the firmware's white balance parameter block:
   - **Placement:** each block is placed on the M9's 50 × 325 zone map and given one of 13 light classes.
   - **Brightness weights:** per class, from the scene brightness Bv. Bv is the APEX value from the exposure: aperture, shutter time and ISO.
   - **Area weights:** from how much of the frame each class covers.
   - **Too few known blocks:** if most of the frame falls outside every class, the result is pulled towards the M9's default.
   - **Limit:** a final clamp stops the white before the M9's lamp limit.

   The firmware's integer arithmetic is reproduced exactly.
4. **Back to the phone.** The chosen M9 white is converted to a camera white on the M9's own preset camera line (darktable's M9 presets, the same line the 4.21 Kelvin table uses). It is then converted back through the same matrix to the phone's camera white.

**When it keeps the phone's white:**

- the flash fired, since the firmware's flash branch isn't modelled;
- the exposure or the phone's white is missing;
- the phone's calibration can't be read;
- the result is invalid;
- the M9 white is more than 0.6 (log R/G, B/G) from the phone's white.

**Live view:**

- The estimate runs once per new tile, about twice a second.
- It is smoothed (35% per tile, at most 90 and 50 zone-map steps).
- It goes stale after 3 seconds.
- Each frame's white is computed from it with that frame's own calibration.

**Photos:**

- The estimate is computed from the RAW once, without smoothing.
- The DNG carries the same white.
- The sidecar records it as `m9AutoWhite424`: the reason, Bv, the phone's light and the M9's light, the lean removed, the zone-map position, class counts and weights, and the white used. It also records `m9AutoWhiteRevision`.

## What was checked

- **Exact port:** on 24 synthetic block sets, the Java estimator gives the same position as the research model in `research/detail1a/wb_auto_estimator.py`.
- **Real M9 photos:** that model, run on the 11 real M9 RAW files, lands a median 4 mired from the white each camera actually chose. The grey estimate behind the 4.19/4.20 lamp white lands 19 mired away. The one miss is a sunlit brick wall, 55 mired too cool.
- **The conversion back:** the preset camera line reproduces the 4.21 Kelvin table to within 5e-8 in xy.
- **Unit tests:** `M9AutoWhite424Test` has 11 tests:
  - the firmware tables and the estimator;
  - the conversion of positions to lights;
  - a grey returns the same white;
  - the lean is removed before the estimator sees the blocks;
  - Bv;
  - live smoothing;
  - RAW blocks;
  - a lamp-lit scene keeps the M9's warmth and a daylight scene stays neutral, when the phone's calibration is accurate;
  - fallbacks;
  - preview blocks.
- **Earlier white balance switches:** the 4.15, 4.19, 4.21 and 4.22 test suites still pass. The 4.19 RAW sampling was moved into a shared helper without changing its result.

## In one lamp-lit room (three phone RAW files, the user's phone)

Rendered at the recommended settings: sensor colour, golden browns, Standard contrast, Medium high saturation, lean +0.0205.

| | Phone's auto white | 4.20 lamp white | 4.24 M9 auto white |
|---|---|---|---|
| Whites (ceiling, door, switch plate), a* / b* | −4 to +1 / +7 to +23 | +3 to +7 / +6 to +15 | −6 to −1 / −2 to +2 |
| Blue wall, b* | −2 to +7 | −3 to +1 | −10 to −7 |
| Yellow chair, saturation | 73 | 51 | 32 |
| Skin hue | 61–62° | 50–51° | 29–33° |

For comparison, the real M9 tungsten chart left its grey at about a* +4.4, b* +10.

In this room the M9 logic corrects the lamp light fully:

- whites come out neutral to faintly green-cyan;
- yellows and wood lose much of their colour;
- skin turns pink.

That is further from a real M9 under lamps than the 4.20 lamp white. The likely cause is the phone's calibration: it reads this room at about 3250 K, against 2750 K on a meter. Through that calibration the M9 logic sees the light at 3040–3120 K, above the M9's limit of about 3000 K, so it applies no warmth. A real M9 seeing 2750 K would stop at its limit and leave the room warm. Nothing in the app can detect this calibration error from the photo.

## Limits

- **Lamp light:** untested against a real M9 RAW, since none exists. On phones whose calibration reads lamps too cool, expect a cooler, paler result than an M9 gives.
- **Daylight:** the decode matches real M9 choices, but every block passes through the phone's calibration first. Phones' ISO reports can differ by about 1 EV, which moves Bv.
- **Scene content:** scenes dominated by one colour can pull the white, as they can on an M9. In a synthetic daylight scene with 20% orange and 20% teal, the white was pulled to 5381 K for a 6506 K light, so that photo would come out bluish.
- **Flash:** not modelled; the phone's white is kept.
- **Phones without the app's controlled live view:** they get the M9 white in photos but not on screen.
