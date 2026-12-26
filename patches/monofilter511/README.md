# M9Cam 5.11 · Colour filters for Monochrom

Based on 5.10. Version code 27524. In Monochrom mode the **WB** button becomes **FILTER**: None (the default), Yellow, Orange,
Red. A long press returns to None. M9 and M10-R modes are not touched, and a Monochrom photo without a filter keeps every pixel.

A real M Monochrom has no colour filters on its sensor, so it has no white balance to set. Photographers change how colours
print by putting coloured glass on the lens. The camera has no such setting; this imitates the glass. Up to 5.10 Monochrom mode
showed the colour modes' white balance dial instead, which hardly changed the picture.

## The weights (`MONOFILTER511`)

A phone still has its colours when it makes the grey, so a filter is another set of the weights MONOGREY433 puts on the phone's
white-balanced X, Y, Z (D50). `patches/monogrey433/README.md` describes that grey.

| Filter | Glass passes from | 6500 K and above | 5000 K | 3500 K and below |
|---|---|---|---|---|
| Yellow | 495 nm | 0.2304, 0.79088, -0.0158 | 0.2809, 0.75844, -0.0355 | 0.0166, 1.00858, -0.0298 |
| Orange | 550 nm | 1.1857, 0.04367, -0.2266 | 1.1466, 0.07172, -0.2149 | 0.5235, 0.60347, -0.1312 |
| Red | 590 nm | 1.9373, -0.64572, -0.2694 | 1.8657, -0.57429, -0.2723 | 1.4706, -0.28168, -0.1652 |

- **How they were fitted.** The response is the one behind MONOGREY433: the KAF-18500 data-sheet curves, with red and blue scaled to
  match two real M Monochrom chart photos. A long-pass glass goes in front of it. The weights follow the grey this gives on
  the ColorChecker, 190 measured surfaces and simulated skies, in L*. The 495, 550 and 590 nm edges are the ones B+W names its
  yellow, orange and light red filters by.
- **Under lamps** the unfiltered grey is eye brightness. There the weights are eye brightness plus the change the glass makes in
  tungsten light.
- **In between** they blend and fade as MONOGREY433 does, on the same scene white.
- **White stays white.** Every set sends the scene's white to 1, as an exposure metered through the glass does. Greys keep
  their value. Clipped highlights stay white at the white points of the photos at hand (0.996 of white or more).

How well three weights follow the modelled glass, RMS in L* on 99 surfaces that were not used in the fit: yellow 0.8, orange 0.5,
red 2.1. No photo taken through real glass on a real M Monochrom was available to check against.

## What to expect

L* before the tone curve, 5000 K daylight:

| | Clear sky | Cloud | Light skin | Foliage | Red | Blue |
|---|---|---|---|---|---|---|
| None | 64 | 87 | 65 | 40 | 43 | 39 |
| Yellow | 58 | 87 | 67 | 43 | 47 | 28 |
| Orange | 53 | 87 | 72 | 42 | 57 | 23 |
| Red | 52 | 87 | 75 | 40 | 64 | 23 |

- Orange and red darken a clear sky about equally. What red adds is paler skin and reds, and darker greens.
- Yellow does almost nothing under lamps, as the glass does there.
- Grain hardly changes at full size, but coarser blotches grow. In flat parts of four real RAWs from a Xiaomi 15 Ultra's main
  camera (two in daylight, two indoors), against no filter: at full size yellow 0.8 to 1.0 times, orange 0.8 to 1.1, red 0.8 to
  1.1; with the photo at a quarter of its size yellow 0.9 to 1.0, orange 1.0 to 1.6, red 1.3 to 2.1. Real glass costs light instead.

## What it touches

- **The photo and the linear DNG** use the filter that was set at the shutter press, also while photos are queued.
- **The viewfinder and its meter** follow it from the next frame. Exposure is metered through the filter, like through real
  glass: a scene of blue sky is exposed longer with red on.
- When the viewfinder cannot trace a frame back to the sensor it uses fixed weights on sRGB. The filter is added to those too.
- **No fixed white in Monochrom mode.** A dialled or measured white has no control there any more, so one left from another mode
  goes back to automatic, a long press on the picture no longer measures one, and the "keep manual white balance" switch is gone
  from Monochrom's settings page. Both colour modes keep all of these.
- The photo's JSON: `monoGrey433.colourFilter511 {revision, filter, glassPassesFromNm}`.

## Checks

- `MonoFilter511Test`: 35 surfaces against the grey behind modelled glass, computed from their spectra in a separate program; whites
  and greys in every light; None bit for bit; no step in the fade; the setting, and the photo that keeps its own; the viewfinder's
  weights equal the photo's from the first frame after a change; the record; the list and the settings pages.
- `RendererSwitchLifecycleTest`: the list, the readout and the long press on the real camera screen.
- `MonoExposureReadinessTest`, `TouchFocusHandoverTest`: no dialled or measured white in Monochrom mode.
- `M9GoldenRenderTest`: four whole photos pinned: the chart through each filter, and a clipped sun through red. No earlier pin moved.
- `patches/monoruns491/host/exact491.cpp` now also tries weights like the filters': red up to 4, green and blue below zero. The one
  pass still equals the separate steps.
- `MonoExif498Test` waits for an idle queue before each submission. It compares a record of how many threads were busy, and a
  thread can count as busy for a moment after its photo is reported done, so the test could fail by chance.
