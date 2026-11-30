# M9Cam 3.70 camera registry

The 3.68 zoom metadata is the parent. The app's cameras are now defined in one place, so a
new camera, such as the M10-R, is an entry rather than a branch through the app. The M9 and
the M9 Monochrom are the first two entries. Pictures, capture and settings are unchanged.

## What changed

- `CameraPort` describes one camera:
  - its persisted identity (the `RenderProfile` value stored under
    `pref_active_render_profile`, still `M9` or `MONOCHROM`);
  - its picker name and the short badge on the camera button (`M9`, `MONO`);
  - whether it is monochrome (no colour filter: the Monochrom pipeline, luminance aids,
    toning and the Monochrom image profiles);
  - its settings menu.
- `CameraPorts` lists the cameras in picker order: `all()`, `of(profile)`, `byId(id)`
  (anything unknown is the M9, as before), `selected()` and `select(camera)`.
- The camera picker shows one card per registered camera and offers toning when the camera
  has it. The camera button's badge, and the settings menu, come from the camera's
  definition. The picker's fixed two-name array is gone.
- `RenderProfile.isMonochrom()` is answered by the selected camera's definition. The same
  answer as before, for every call.

The renderers are untouched: the golden render check passes on 3.70 against the pins made
on 3.68, without re-pinning.

## Decisions still made on "monochrome?"

About 45 places outside the picker and menu still ask `RenderProfile.isMonochrom()`, now
answered by the registry. For a colour camera such as the M10-R they behave as for the M9.
When the M10-R defines what it needs, each one gets classified as one of:

- **Pipeline routing** (the camera's own capture, exposure or render path):
  - still capture and bracketing in `CaptureController`;
  - the preview renderer (`GLPreview`);
  - the save queue (`M9PrimaryRenderQueue`, `DefaultSaver`);
  - exposure selection (`IsoExpoSelector`, `MonoExposurePlan1A`).
- **Monochrome behaviour:**
  - luminance histogram and display aids;
  - tap metering (`TouchFocus`, viewfinder);
  - no lens falloff in preview (`MainRenderer`);
  - profiles screens;
  - AE-L variants.
- **Per-camera keys:** the focus and tracking controllers' per-camera state keys.

## Tests

- `CameraPortsTest` (4): every stored identity has exactly one camera; the definitions match
  the M9 and Monochrom as they were; stored values read as before; the selected camera
  follows a capture in flight.
- `M9CameraPickerTest` (3) uses the registry host, with the same assertions as before.
- All 570 selected suites pass, along with the golden render check.

## Build

```sh
python3 scripts/ci/prepare_370.py "$STAGING"
```

`verify-m9cam-current.yml` builds, tests, golden-checks and packages it as the newest version.
