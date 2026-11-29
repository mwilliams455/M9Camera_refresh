# M9Cam 3.65 camera picker

The 3.64 zoom-wheel installer is the parent. The lower-right camera name opens a photographic picker. Switching cameras uses the existing renderer lifecycle and restores the picker after preview startup. Monochrom exposes Neutral, Sepia, Cool and Selenium through the existing toning preferences. The reference thumbnail uses the selected hue and strength. Saturation, contrast and toning strength are available in the existing image settings.

## Build

Run from the repository root with Python 3.11+, Android SDK 36, build-tools 35.0.0, NDK 27.0.12077973, CMake 3.22.1 and JDK 17. Choose a fresh source directory outside the checkout. The stage verifies the parent, patch contents and resulting source hashes.

```sh
python3 scripts/ci/prepare_365.py "$STAGING"
(cd "$STAGING/PhotonCamera_365" && bash gradlew :app:assembleDebug :app:testDebugUnitTest --tests '*M9CameraPickerTest' --tests '*RendererSwitchLifecycleTest' --tests '*MonoImageProfilesTest' --tests '*M9Zoom*Test')
python3 patches/camerapicker365/package.py "$PARENT_APK" \
  "$STAGING/PhotonCamera_365/app/build/outputs/apk/debug/M9Cam_3.65_CAMERAPICKER-debug.apk" \
  "$ANDROID_HOME/build-tools/35.0.0" "$STAGING/PhotonCamera_365/key/PcamLeak.jks" installer
```

Use the signed 3.64 installer from build run 46268953424 as `PARENT_APK`. The packager verifies its SHA-256 before reusing its native camera libraries. It checks every camera asset, the update signing certificate, Android package and version, and final alignment. Supply the existing test-key password at the prompt or through `M9_SIGNING_PASSWORD`.

## 3.66 manual controls

For the manual ruler fix, run `scripts/ci/prepare_366.py` and build `PhotonCamera_366`. Use the same packaging command with `--manual-rail`, the signed 3.65 parent and the Gradle output `M9Cam_3.66_MANUALRAIL-debug.apk`. The renderer-switch regression exercises all five manual controls and checks the zoom wheel against the open ruler and the closed camera bar.

## 3.67 zoom pane

Run `scripts/ci/prepare_367.py` and build `PhotonCamera_367`. Package with `--zoom-pane`, the signed 3.66 installer, and the Gradle output `M9Cam_3.67_ZOOMPANE-debug.apk`. Pinching the viewfinder or holding a lens shortcut temporarily replaces the manual controls with the zoom wheel. Back or two seconds of inactivity restores the shooting controls.

## Thumbnail and lettering

The bundled sample is a reduced copy of Rachel Michetti's CC0 photograph of coffee at Pikolo Espresso Bar, from scikit-image v0.20.0 (`skimage/data/coffee.png`). The source documents permission [in the coffee dataset entry](https://github.com/scikit-image/scikit-image/blob/v0.20.0/skimage/data/_fetchers.py). The photo cards illustrate the choices. The live viewfinder uses the active camera renderer. The M9 Instrument font is original lettering for this app.
