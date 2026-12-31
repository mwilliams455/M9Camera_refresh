# KEEPEXPOSURE544 and BYCOLOUR544: the exposure can stay when the lens changes, and strong colours lose their speckle too (5.44)

Two things seen in one series of photos through all four lenses of a phone. Neither part knows the maker or model of a phone.

## 1. Speckle by colour (BYCOLOUR544)

The step that takes colour speckle out of finished M9 and M10-R photos ([colourspeckle515](../colourspeckle515/README.md)) measures the speckle of a photo by brightness. But a strong yellow has two to three times the speckle of a grey as bright: there is little blue in it, and the picture's curves are steepest where a channel is low. The step took the rest for real colour and left it in patches.

Measured in 41 photos taken in both colour modes through three lenses, ISO 200 to 6400: how much more a colour has follows one rule, the same in both modes and for coarse and fine speckle within 15 %. It depends on how far blue (Cb) or red (Cr) lies below grey, and on brightness. Near grey it is 1; in a bright yellow it is 2 to 3 for blue, and in a bright blue nearly 2 for red.

- The speckle of every small area is counted as what a grey would have there, so a photo full of yellow is measured like any other.
- What counts as speckle is then set for each place by its own colour, after filtering, so that speckle does not decide about itself.
- Never more than what counted as speckle before at most: stripes in two yellows are no less a pattern than stripes in two greys.
- Rounding to whole levels is the same in all colours and is not multiplied. A clean yellow picture is returned untouched, as a clean grey one is.

Speckle left in three photos of coloured toys in dim daylight (median over small even areas; before any step, with the step of 5.43, now):

| | before | 5.43 | 5.44 |
|---|---|---|---|
| strong yellow, main camera | 6.0 | 5.5 | 1.7 |
| orange, main camera | 5.8 | 3.7 | 1.5 |
| strong yellow, telephoto | 9.0 | 4.1 | 2.1 |
| orange, telephoto | 9.3 | 6.2 | 2.5 |
| light blue (red speckle), telephoto | 7.7 | 4.3 | 2.2 |
| strong yellow, ultra-wide | 8.9 | 4.1 | 1.8 |
| orange, ultra-wide | 9.2 | 4.8 | 2.3 |

Greys are as they were. Real colour stays: in older photos of both modes the colour of areas about 40 pixels wide changed by at most .4 % more than with the step of 5.43, but for one very dark 50 MP photo of a window (1.7 % instead of .7 %). The step takes about a fifth longer.

The photo's record says from now on that its levels are those of a grey (`colourSpeckle515.levels`: `BYCOLOUR544`). The setting is the same one, **Clean colour speckle**.

## 2. Keep the exposure when changing lens (KEEPEXPOSURE544)

Each lens meters what it sees, as a Leica does. A telephoto pointed at a bright window is then darker than the picture of the whole room, and the ultra-wide brighter: in one kitchen by a stop each way. Whether that is wanted is a matter of taste, so this is a setting: **Keep the exposure when changing lens**, off by default, in all three modes.

- The next lens starts with the exposure of the one before, so that what is in both pictures is equally bright. Exposure compensation is on top, as always.
- The aperture alone does not say how bright a lens is. On the phone measured, one telephoto needs about 1.6 stops more than its f-number suggests. The match of a lens (**Lenses**) has known this number all along, and it agreed with four series of photos to about .2 stop. So the setting works between lenses that are matched, through the lens they are matched to. An unmatched lens meters for itself.
- A lens with only one opening now says its f-number itself when it is matched, because the frame of a lens opened as one of several can carry another one's. Only the match's note of the brightness depends on it, and with it the by-hand comparison's check that nobody changed the light.
- The number is in the shared lens file as well (`brightness`), as an optional field. Files without it stay valid.
- It is let go when the light changes: when the lens's own meter moves by 1 stop from what it first said (½ stop after a minute), or when it differs from the kept exposure by more than 2 stops. Half a second must confirm that, and the exposure then goes over within a second.
- It never holds against the photographer: a spot, an ISO or a shutter time set by hand ends it, and is not passed on.
- A lens that was only passed through, for less than a second, passes on what it was given, not its own first guess. After five seconds without the camera, nothing is kept.
- In near darkness the exposure stops where Auto stops.
- Under an exposure lock and during a bracket the exposure is the locked one; what was kept is still there afterwards.
- During the lens setup every lens meters for itself.

The photo's record says what became of it (`keptExposure544`: `keeps`, `state`, and by how many stops the exposure is over the lens's own meter).

## Checks

- 2,567 tests in one process, no failures. New: `LensExposure544Test` (24), `KeptExposure544Test` (8, the exposure plans of M9 and Monochrom mode) and `M10RKeptExposure544Test` (4, through the real viewfinder meter to the photo's exposure). One more each in `LensShared529Test` and `ColourSpeckle515Test`'s check of the native code.
- Changed test: `LensLight534Test.aMuchDarkerLensIsNoChangedLight` described a lens wrongly through the f-number of its frame. It now does so through the lens itself, and through the frame for a lens that does not say.
- The tests get 1 GB of memory instead of Gradle's 512 MB. They run in one process and had come to the edge of it; nothing in the app depends on this.
- 107 faults planted one at a time; the tests notice each of them.
- The host test of the speckle step has new pictures (grey, yellow and blue side by side; a picture of only yellow or blue; faint speckle in a yellow below a grey; orange dots and stripes in a yellow thing; a clean yellow picture). Same result to the last bit on x86 and ARM, no complaint from the address, undefined-behaviour and thread checkers. 51 faults planted in the step are noticed but for two, each of which another check in the step makes harmless.
- Reference pictures: 15 of 148 changed, on purpose, all of them rendered with the speckle step: `patches-50mp+speckle515` in M9 mode, and in M10-R mode the `speckle515` cases, the `lens517` cases and `skin520-new-installation`. Averaged over areas about 100 pixels wide, the colours of those test charts moved by at most 1.2 Lab units, in the most saturated green, and by less than .5 in 95 % of the picture. No picture without the step changed, and none in Monochrom.

## Limits

- **Not tried on a phone yet.**
- Kept exposure can be wrong for the new view: a window that was fine in the picture of the room fills the telephoto's and burns out. That is why the setting is off.
- Coming back to a lens, its exposure stays the kept one until its own meter moves.
- In M10-R mode, a photo taken before the viewfinder of the new lens has shown anything uses the phone's own exposure, as before.
- Red things: most of what looks like red speckle in them is texture, and it stays.
