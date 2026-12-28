# M9NOGUARD524: the Tungsten guard is gone (5.24)

In lamp light the Tungsten guard took 25 % off yellow and 16 % off green in M9 mode's finished colours, fully below 3200 K and not at all from 4500 K.
5.23 switched it off by default and set out why (`patches/m9truedefault523/README.md`, section 2): a real M9's lamp-lit RAW through the app's M9 steps
matches the camera's own JPEG to 1.1 (mean CIEDE2000) without the guard and to 3.6 with it, and it turned skin 9 to 13 degrees back to red. 5.24 takes it out.

M9 mode only. Whoever had it off, as every phone has since 5.23 unless somebody switched it on, gets the same photos bit for bit. Whoever had switched it on
gets fuller yellows and greens and more golden skin under lamps.

| Gone | Where it was |
|---|---|
| The switch and its two texts | `preferences_m9.xml`, `preferences.xml`, `m9_menu.xml` |
| `M9TungstenGuardSettings` and its test | Photo queue, exposure brackets, viewfinder, JSON |
| The weight worked out from the light | `M9R35Renderer`, `CameraFragment`, `M9GpuPreview2A`, `M9PreviewFrameState1W` |
| The uniform `uM9Tungsten2A` | `main_fs.glsl`, `MainRenderer`; the integer colour step it sat in is now `pairedChroma2A` |

Nothing reads `pref_m9_tungsten_guard` or `pref_m9_tungsten_guard_v523` any more, so a stored "on" has no effect.

JSON: `tungstenGuard` says `removed_M9NOGUARD524`. The other `tungstenGuard…` fields, `tgWeight`, and the viewfinder's `tungstenWeight` are gone.

## What stays

- The native colour steps still take one factor for yellow and one for green. The renderer always passes 1 (`CHROMA_AS_IT_IS`). Changing those signatures would
  touch every kernel and its parity checks for no change in a photo.
- The Monochrom renderer has a copy of the M9 colour code from before the switch existed, guard included. A Monochrom photo is finished before it gets there.
- M10-R mode's own guard was retired long ago (`tungstenGuard3J`).
- The name `M9TUNGSTENCONT1A` in the viewfinder's record. It is about holding the last good colour source for a second, which goes on.

## The pinned pictures

The golden renders of M9 mode had the guard on. It acted on 12 of the 52: five `m9/colour521-` cases with some lamp in their light, and seven `m9/noise-`
cases, whose made-up light reads as warm too. Those change on purpose. Their new pins come from 5.23 with its guard off, not from this version, and 5.24
gives all 52 bit for bit.

## Checks

- `M9NoGuard524Test` (4, new): no screen and no text offers it, a stored "on" changes nothing, all eleven native colour calls get 1, no trace in the
  viewfinder's shader and record.
- `M9BracketTest`: what a bracket freezes is now shown with the falloff strength. `M9SettingsFixed474Test`: the viewfinder's fallback goes to the display without a
  colour step. `M9WhiteBalance415Test`: the viewfinder's yellow lift and its reach are the photo's, one by one.
- Golden render: 52 M9 and Monochrom pictures equal 5.23 with its guard off, 65 M10-R pictures are unchanged.
- The viewfinder's integer colour step, before with the guard at 0 and after, over all 16,777,216 colours in three settings: no difference.
- 2,032 unit tests. 15 planted faults, one at a time: each is caught by these tests.
- No native code changed.
