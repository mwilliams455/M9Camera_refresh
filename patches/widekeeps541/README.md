# WIDEKEEPS541: a wider lens takes the light over from the main camera as well (5.41)

Since 5.35 a matched telephoto keeps the light that a wider lens read just before, since 5.36 with the finished white of M9 Auto, and since 5.37 the two viewfinders tell which half of its match that light needs. A wider lens, or one of the same length, went on reading the light for itself. It only got a correction for its automatic white, measured once, in the scene of its match (`LENSEVEN527`).

That correction does not hold. In six scenes on one phone the ultra-wide's automatic white was between 5% too weak and 2.5% too strong in red, compared with the main camera's, and right on average. So the step of one scene is mostly that scene's own error, and in the next it is added to a new one. After one setup the ultra-wide was too warm in a kitchen under lamps, after the next one too green and too blue.

## What the app does now

**Every matched lens keeps the light another lens has just read**, whatever its focal length. All that telephotos had comes with it: the light itself, the finished white of M9 Auto, the temperature shown, and the choice between the daylight and the lamp half of the match. It counts for M9, M10-R and Monochrom mode, for photo, RAW and viewfinder, and within the same minute as before.

A lens that sees as much as its reference differs from a telephoto in one way: its own reading of the light is worth more. So

- it lets go of the kept light when its own reading has changed by more than 12% for half a second (a telephoto: 50%, or 12% after a minute),
- from then on it reads the light itself, for the next lens as well,
- the reading that later ones are compared with is taken only once the phone says that its white balance is at rest, or after three seconds. Until then a change is the camera settling, not another light.

**The step measured in the match is only used for telephotos.** A wider lens that has nothing to keep, because the app was opened with it or the last reading is too old, uses its phone's own automatic white as it is. The step stays on record in the match.

**Laying the views over each other works for a wider lens too.** There the main camera's view lies in the middle of the wide one. Around the size that fits best, two finer steps were added, for all lenses: 3% between two sizes leaves the edges of a large view half a pixel apart.

The messages after a match and after the lens setup say what holds for the lens. There is no switch, since this replaces a correction that was wrong, and nothing depends on the maker or model.

## Tried on finished photos

Ultra-wide against main camera, whites and greys in both views, by how far their colours are apart (CIELAB). All three scenes are the same kitchen under lamps, photographed one lens after the other:

| | 5.40 | 5.41 |
|---|---|---|
| Noon | 4.8 | 1.2 |
| Late afternoon | 4.3 | 1.7 |
| Night | 4.4 | 1.4 |

The stronger colours in both views: 5.4, 5.6 and 5.6 before, 2.2, 5.2 and 4.3 now. Most of what is left there is brightness: each lens meters its own view, and the ultra-wide's photos of the last two scenes are lighter.

The app's own comparison of the views, run on these RAW files, finds the ultra-wide's views alike by .97, .95 and .96 (.90 is needed) and picks the lamp half each time. Without the finer steps it was .97, .93 and .94. Views of different scenes reach .68 at most.

## Checks

- The whole suite in one process, as on GitHub: 2,467 tests, no failures. Tests that expected the match's step on a lens that is no telephoto now use a telephoto, or say that the lens has no step: `LensEven527Test`, `LensMatch526Test`, `LensMatchSession526Test`, `LensShared529Test`, `OwnWhite533Test`, `M10RLensMatch526Test`, `LensMatchFeedback526Test` and `LensSetupScreen530Test`. `onlyLongerLensesKeepALight` in `LensKeepsLight535Test` became `everyMatchedLensKeepsALight`. `KeepsWhite536Test`, `M9WarmLimit540Test` and `LensSameView537Test` now try ultra-wides as well.
- 57 planted faults, each found by a test. One was only found after a test had been added.
- A test on simulated phones that never report their white balance as at rest showed the views being compared only after three seconds. They are now compared after one second on every phone.
- Reference pictures: the 70 of M9 and Monochrom mode and the 78 of M10-R mode are unchanged. The matched lens in them is now recorded as a telephoto (`LensMatchGolden526`), because five of them show the step.

## Limits

- **Not tried on a phone.** Three scenes, all from one phone and all under lamps. The other maker's phone in the tests is a simulated one.
- The comparison of the views was tried on RAW files. On the phone it works from the viewfinder, and there a telephoto's views have been less alike than in the RAW files. If it decides nothing, the temperature chooses between the halves; then the three scenes are at 1.5, 1.9 and 2.5.
- Opened first, the ultra-wide reads the light for itself, up to 5% off in the scenes above.
- A mixed scene, where the ultra-wide sees a window that the main camera does not, is photographed in the main camera's light, unless the two readings are more than 50% apart.
- Telephotos keep their step for the case that they have no light to keep. The scenes on hand do not show whether it helps them.
