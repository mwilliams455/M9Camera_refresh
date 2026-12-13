# M9Cam 4.38 · Zoom steps

Built on 4.37 M10-R shading and 4.36 camera resume.

## Controls

Long-press a lens button or pinch to open the wheel. Tap the values below the
index to step one position wider or longer. The choices follow the existing
millimetre or zoom-factor setting. A 24 mm lens, for example, offers 28, 35,
40, 50 and 60 mm before a 72 mm lens. The scale prefers native lenses near a
digital stop, omits unreachable intermediate crops, and honours the current
lens lock. With digital zoom off, steps visit only the physical lenses.
The wheel keeps its existing drag and release behaviour. Accessibility scroll
actions also advance one step.

The pinch gesture keeps the unsnapped product of successive scale factors
until the fingers lift. Small movements can now escape lens snap and switch
hysteresis. Reversing at the limits takes effect immediately.

## Preview

Adapt the zoom part of [PhotonCamera 32d4d16](https://github.com/eszdman/PhotonCamera/commit/32d4d16032ac714ff95998199a4ee5acf2479e17).
Use the digital part of the zoom ratio on a camera that advertises a usable
range. A legacy, crop-only or rejecting camera uses a sensor crop. Neutralize
any prior non-identity transform on a reused builder before switching modes.
The logical video path and the full-sensor still request remain unchanged.
No changes to RAW stream selection, rendering, shading or file metadata.

## Checks

Twenty new tests cover the directional steps and haptics, small pinch
increments and reversals, lens limits, touch cancellation and drag, accessible
actions, and request behaviour on Android 9 and 15.

On a phone, try both label settings, slow pinches through a lens transition,
and repeated taps with the lens lock on. Compare a subject near the viewfinder
edge with the saved JPEG at the same zoom. Check M10-R RAW + JPEG as well
as M9 and Monochrom.
