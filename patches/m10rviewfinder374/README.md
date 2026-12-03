# M9Cam 3.74 M10-R viewfinder fix

Selecting M10-R in 3.73 recreated the camera screen. During layout inflation, the parent renderer called the M10-R orientation setter before the subclass had allocated its rotation matrix. Opening the app with M10-R already selected used the same constructor and could crash again.

The M10-R renderer now uses the superclass constructor that defers orientation setup. Its own constructor applies the usual 180-degree rotation after field initialization.

The Robolectric regression `RendererSwitchLifecycleTest.m10rOpensAfterSelectionAndAgainOnRecreation` opens the camera fragment with the M9, selects the M10-R, recreates the activity with that selection still saved, then switches to Monochrom and back to M9. It checks the actual viewfinder class after each recreation. On the 3.73 production source it reproduced the handset’s `Matrix.setRotateM` exception. It passed on 3.74 with Android API 35 and a simulated camera.

Reconstruct the project with `python3 scripts/ci/prepare_374.py DEST`. The APK uses package `com.m9project.m9cam.photon` and version code `27374`.
