# M9Cam 5.10 · The M10-R's own white balance presets

Based on 5.09. Version code 27523. In M10-R mode, **WB** opens the camera's list: Auto (the default), Daylight, Cloudy, Shade,
Tungsten, Fluorescent (warm), Fluorescent (cool), Flash, Colour temperature (2,000 to 13,100 K), Measure centre spot. A long
press on WB returns to Auto. M9 and Monochrom are not touched, and neither is Auto.

Before, M10-R mode offered Auto, a measured spot, or a temperature dialled in the phone's own terms.

## Where the numbers come from (`M10R_WHITE510_FIRMWARE_PRESETS`)

The app already carries the block of the M10-R's firmware that its Auto white reads (`m10r_wbselector3y/ca9_default_k3r.bin`).
The camera's fixed whites are in the same block, as positions in the plane Auto works in:

| Offset | Contents |
|---|---|
| `0x1C2`, `0x1D2` | x and y of 8 presets: tungsten, fluorescent warm, fluorescent cool, daylight, flash, shade, cloudy, one without a confirmed name (not offered) |
| `0x1E2`, `0x262` | x and y of 63 temperatures: 2,000 to 5,000 K by 100, to 8,000 K by 200, to 13,100 K by 300 |

The body's calibration turns a position into red and blue gains by the integer arithmetic Auto ends with. Green is 256.

| Preset | Position | Red | Blue | Where that is |
|---|---|---|---|---|
| Tungsten | 332, 125 | 590 | 555 | 3,230 K |
| Fluorescent (warm) | 292, 144 | 661 | 520 | 3,630 K |
| Daylight | 221, 249 | 840 | 392 | 5,290 K |
| Cloudy | 209, 272 | 885 | 372 | 5,880 K |
| Fluorescent (cool) | 199, 268 | 923 | 376 | 6,060 K |
| Shade | 197, 298 | 923 | 352 | 6,600 K |
| Flash | 193, 295 | 936 | 354 | 6,640 K |

Leica's numbers on the temperature scale sit 50 to 180 K below where the gains really are: 3,200 K is 3,378 K.

## What it does

- **The same gains on every phone.** The renderer solves the phone white that gives exactly those gains through the lens's own
  calibration, with the registered red numbers where there are any (`M10RWhiteFix481`). The phone's opinion of the light plays
  no part.
- **Only colour changes.** The phone's request stays on its automatic white, so the RAW samples, the exposure and the meter are as
  on Auto.
- **One white everywhere.** The photo, the RAW's as-shot white, the preview of a RAW saved alone and the viewfinder go through
  one function. The viewfinder draws its table once per setting, and still takes out the phone's gains frame by frame.
- **The setting at the shutter press** counts, also for photos that are still being processed.
- **A measured spot comes first.** Letting it go returns to Auto. Choosing from the list drops it.
- **EXIF** says manual white balance for a chosen white.
- The photo's JSON: `m10rPhotoWhiteBalance.leicaWhite510 {mode, firmwarePosition, firmwareGainsRGB, renderedGainsRGB, kelvin,
  tintUv, phoneNeutral}`, and `route449` `LEICA_WHITE_510`. If a white cannot be solved the photo falls back to Auto and
  `leicaWhite510.status` says `UNAVAILABLE_USED_AUTO` with the reason.

A preset does not look at the scene. Daylight under a 2,700 K lamp comes out strongly orange, as on any camera. In three photos
under such lamps Auto is nearly neutral (white things at b* -1 to +4), 3,000 K keeps a gentle warmth (+8 to +16), 3,400 K is
clearly cream (+18 to +26) and 4,000 K orange (+32 to +42).

## Checks

- `M10RWhiteBalance510Test`: positions and gains against values worked out from the firmware's arithmetic in a separate program;
  every preset and temperature reaches the renderer with the firmware's gains; the setting at the shutter; the measured spot;
  fallback; the viewfinder's identity, unchanged on Auto.
- `RendererSwitchLifecycleTest`: the list, the temperature list, the readout and the long press on the real camera screen.
- `M10RPhotoDate501Test`: the EXIF tag.
- `M10RGoldenRenderTest`: three whole photos pinned. For three settings the photo, its RAW, the RAW-only preview and the
  viewfinder have one white, whatever the phone thinks of the light. Auto and a measured white give the same pixels as before:
  no earlier pin moved.
