# M9Cam 4.74 · M9 test settings made permanent

Based on 4.73. The package is unchanged and the version code is 27487. Every M9 colour photo now uses the settings that were on in the 13:36 test photo of 20 December 2026: the yellow fix, the backlight rule and the plain M9 meter. The five M9 test switches from 4.67 to 4.71 are removed from both settings screens. Monochrom and M10-R photos are unchanged.

## What changed

**The yellow fix is the M9 colour** (`M9YellowFix468`, `M9YELLOWFIXED474`). Each M9 colour photo is now rendered once, with the colour that was the `B_YellowFix` JPEG in 4.68 to 4.73. Under lamps (3400 K and warmer) it uses the lamp correction; in daylight (4400 K and cooler) it uses the 4.72 yellow lift (up to +35% colour strength, turned 2° to hold the hue); in between it blends the two by mired. No `A_Current` or `B_YellowFix` pair is saved any more: one JPEG per photo, named as before 4.68.

**The live view shows the yellow fix.** From 4.68 to 4.73 the live view showed the `A_Current` colours whatever the switch said. Now:

- The lamp correction is part of the live view's colour matrix: the same builder as the photo makes it.
- The daylight lift runs in the live-view shader (`uM9YellowLift468`), after golden browns and oranges, as in the photo. It has the same gain, turn, hue window and strength limits.
- Its strength comes from the same light reading as the photo's.
- When the live view cannot invert the phone's processing (its fallback path), no lift is drawn, as golden browns and oranges are not drawn there either.

**The backlight rule and the plain M9 meter are always on in M9 colour** (`M9Backlight469`, `M9PlainMeter471`, `M9SETTINGSFIXED474`). M9 Auto meters as in the 4.71 to 4.73 photos taken with both switches on:

- A plain centre-weighted meter sets the exposure.
- In a backlit scene, the backlight rule places the subject and takes precedence.
- Exposure compensation adds on top of Auto instead of holding it.

Monochrom keeps its own centre-weighted meter, and the M10-R its own exposure: neither reads these rules.

**The lamp test is removed at Full warmth** (`M9LampTest467`). The lamp comparison switch and the warmth list are gone. Full warmth was the default and what the recent photos used, so photos and the live view do not change from this.

**Settings screens.** Both the M9 settings screen and the full settings screen lose the five entries: lamp comparison, lamp warmth, yellow comparison, backlit subject, plain M9 meter. Their text is removed. Values the phone already saved for them are no longer read.

## What this changes in photos

- **Daylight, M9 colour:** strong yellows, yellow-greens and orange-yellows are stronger than before 4.72's switch was turned on. Greys and other colours are unchanged. In the golden test scenes, which are lit at about daylight, up to 16.7% of a chart's pixels moved, by up to 38 code values (54 on the colour ramp). The median rise in colour strength is 3 to 17%.
- **Lamp light, M9 colour:** the lamp correction, as in the `B_YellowFix` photos.
- **Exposure, M9 colour:** as with both exposure switches on. Older scene placement steps do not act while the plain meter sets the exposure. Two of them are the +0.25 EV lift for a dark tracked subject and the −0.25 EV trim for a bright face. They act only when the plain meter has no fresh reading and the older placement sets the exposure. Then exposure compensation adds on top of them instead of replacing them.

## Limits

- The live view's lift works on each displayed pixel. The photo's lift works on pairs of pixels that share colour. Colour edges can differ slightly between the live view and the photo.
- The new shader code was compiled here with the Android NDK's shader compiler and checked against the photo's constants in a test. It has not run on the phone's GPU yet. The first live view on the phone is its first real run.
- Making the settings permanent removes the way to compare against the older looks in the app. The older behaviour remains in 4.73.

## Checks

New `M9SettingsFixed474Test` (5):

- Neither settings screen offers the five removed keys.
- Every photo gets Full lamp warmth with no comparison.
- The yellow fix is on.
- The backlight rule and the plain meter act in M9 colour only, not in M10-R or Monochrom, and read no switch.
- The live-view shader carries the lift with the photo's constants, after oranges, on the ready path only, and the renderer sets it from the frame.

Updated tests:

- `M9YellowFix468Test` (11): the three comparison tests go; one always-on test is added.
- `M9Backlight469Test` (10) and `M9PlainMeter471Test` (8): on/off now follows the mode instead of a switch. The plain meter's menu test goes.
- `M9TrackedSubjectMeterTest` (9): with compensation set, the subject lift and face trim now stay, because compensation adds to Auto.
- `M9LampMenu467Test`, `M9YellowMenu468Test` and `M9BacklightMenu469Test` are removed with their switches.

The full CI test list passes: 1562 tests, 0 failures.

Golden render: on a desktop run, 4.73 reproduces all 30 pins. 4.74 changes 20 of the 23 M9 colour cases. Only yellow, yellow-green and orange-yellow pixels move; no grey pixel moves; output sizes are unchanged. The 7 Monochrom cases are unchanged. The M9 colour cases are re-pinned from 4.74 (see `scripts/ci/golden/README.md`).

Packaging checks that the built app contains the 4.74 markers, contains none of the five switch keys or the `A_Current`/`B_YellowFix` names, and carries the new live-view shader.
