# FRONTCAMERA548, OTHERPHONES548: the front camera opens, and phones with less of a calibration get their photos (5.48)

## The front camera

PhotonCamera, which M9Cam is built on, opens the lenses of phones of two brands as parts of camera 0 (`0-2`, `0-3`, ...). It did so for every lens, also for those that camera 0 does not contain. Android refuses that, and the front camera is such a lens on most phones. A phone that reports one of these brands, whether it is one or not, could not open its front camera at all.

- **Android is asked which lenses belong together** (`CameraRoute548`). On these brands a lens is opened through camera 0 only if camera 0 contains it. All other lenses have their own name.
- **The saved list of lenses is put right** at the next start, and the camera that was in use, if it was one of them. Names that Android accepts stay as they are, so the rear lenses keep their settings and their lens matches.
- **A lens that never opened is asked for the other way**, on its own instead of as a part or the reverse, before the app gives up. Each way is tried once, a name that opened once is never changed, and it is not done at 50 MP, where the size can be the reason.
- **Selfies with the phone held sideways stand upright.** The rule for turning the picture was the one for rear cameras; a front camera sees the phone turn the other way round. They are saved as others see you, not mirrored like the viewfinder.

## Other phones

- **One calibration light is enough.** Android asks a phone with RAW for the colour matrix of one light only; the second light, and the calibration and forward matrices, can be missing or full of zeros. M9 and Monochrom mode then lost every photo, and Monochrom also did when no light was exactly D65. `PhoneCalibration548` fills in what is missing: the first light counts for every light, no calibration matrix means a phone like its model, and a missing forward matrix follows from the colour matrix as in the DNG specification. What a phone does give is used unchanged. All three modes, the viewfinder, the white balance presets and the DNG read it from there.
- **No map of the lens's brightness, and still a photo.** M9 and Monochrom mode lost the photo; now the corners stay as dark as the lens makes them. M10-R mode did that already.
- **The M9 viewfinder is no longer green.** Android's neutral point says which mix of red, green and blue is white, and only the proportions count. Most phones give green as 1; the simulated ones give 255 for all three. M9's simpler viewfinder, for phones whose picture cannot be taken back to what the sensor saw, took green as 1 and made red and blue 255 times too dark. It should have left the white alone in the first place: whether a lens match had changed it was decided by comparing two objects, and Android hands out a new one each time it is asked. The white is now brought to green 1 where it enters (`LensEven527`), for all modes, and compared by what it is.
- **A phone without a gravity sensor** saved every photo as if it had been held upright. It now uses the accelerometer.
- **A camera that gives apps no RAW pictures** says so, instead of "Tap Retry 12.5 MP".
- **Two neural networks of PhotonCamera (43 MB) are no longer loaded at every start.** They belong to its merging of several frames, which no M9, Monochrom or M10-R photo uses, and still load when something asks for them.
- Depth sensors are no longer listed as lenses.

No new brand or model checks. The old one stays, but now it only decides which of two ways that Android accepts is used. There is no switch.

## Checks

- The whole suite in one process, as on GitHub: 2,663 tests, no failures. Thirty-eight of them are new: `CameraRoute548Test` (14), `PhoneCalibration548Test` (14), `PictureTurn548Test` (6) and four in `CameraReturnTest`.
- Two older tests changed. `OpenMpCopies473Test` expected the two neural networks to load with the app; it now expects that they do not. `CameraStartupTest` runs the camera code without the rest of the app, and a failed start now looks at the app's settings, so the test supplies them. `LensEven527Test` and `LensShade538Test` check more than before.
- 79 planted faults, all found. About a dozen were missed at first, mostly in the calibration code: the tests looked at grey, and grey stays grey even with a matrix whose rows and columns are swapped. The tests now check the numbers as well.
- Reference pictures: the 72 of M9 and Monochrom mode and the 80 of M10-R mode are unchanged.
- With 5.47, simulated phones with Android 15 and 16 show the faults: no front camera, no photo in M9 and Monochrom mode, and a green M9 viewfinder. They are checked again with this version's installer once it is built (`.github/workflows/other-phones.yml`).

## Limits

- **Not tried on a phone.** The simulated phones have two cameras, one calibration light and no lenses that belong together.
- A phone with one calibration light is as good as that light: under very different light its colours are less exact than on a phone with two.
- Lenses that were never measured or matched look the way their maker's calibration describes them, as before.
- A camera that gives apps no RAW pictures cannot be used in any of the three modes.
- Selfies are saved as the camera saw them, not mirrored as in the viewfinder.
