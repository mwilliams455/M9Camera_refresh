# M9 scene white (4.26)

With auto white balance selected, the camera now decides how to set the white from the scene itself. The **M9 lamp white** and **M9 auto white (test)** switches are gone from the settings screens. Their methods both still run, and the scene picks how much each one counts.

## How the white is chosen

Every photo and live frame gets its white from three sources:

- **Lamp white** (4.19/4.20, with the 4.25 self-check). It keeps the warmth a real M9 left under lamps, relative to the light it measures, so a phone whose calibration misreads lamp colour temperature still gets the warmth. Towards daylight colours it fades out, and it falls back to the phone's white when it doesn't trust its own reading.
- **The M9 estimator** (4.24, decoded from firmware 1.216). On 11 real M9 photos taken at EV 10–13, it landed a median 4 mired from the white each camera chose. It keeps the phone's white when it fails, when the flash fired, or when its white is far from the phone's.
- **The phone's own auto white**, for whatever the other two leave.

The M9 estimator's share depends on scene brightness: `s = smoothstep((EV100 − 8) / 2)`. That is the exact complement of the lamp white's 4.20 brightness guard, so in log space the weights are:

| Source | Weight |
|---|---|
| Lamp white | colour fade × self-check trust × (1 − s) |
| M9 estimator | s, when it found a white |
| Phone | the rest; never negative |

| Scene | White |
|---|---|
| EV100 8 and below (rooms, evenings) | Exactly 4.25's lamp white |
| EV100 10 and above (outdoors in daylight) | Exactly 4.24's M9 estimator |
| In between | A smooth mix, so the white never jumps as the light changes |

The scene EV100 is the lamp white's: the exposure, corrected by the frame's median level. When that is unknown, it is the exposure's own APEX Bv + 5.

The learned phone tint (4.22) is always given to the M9 estimator. Where nothing has been learned yet, that is no change. Presets, Kelvin values and the measured white are not touched.

## Where it runs

- **Photo and DNG:** `M9CaptureParameters.withSceneWhite` runs both estimators on the photo's own RAW and combines them with `M9SceneWhite426`. The phone tint is frozen at the shutter.
- **Live view:** the live probe tile feeds both estimators twice a second whenever auto white is selected, and `M9SceneWhite426.forLive` combines them the same way.
- **Sidecar:** `m9SceneWhite426` records the revision `M9SCENEWHITE426`, the scene EV100, the M9 share, the three weights, each estimator's reason, and the phone and final whites. `m9LampWhite419` and `m9AutoWhite424` are now both recorded on every auto photo. `applied` in each means only that the method found a white; the weights say how much of it was used.

The old switch keys are no longer read by the camera. The 4.25 one-time setup is unchanged.

## What it was checked against

Every sidecar sent so far, placed by scene brightness:

| Photos | EV100 | Result in 4.26 |
|---|---|---|
| All indoor photos, 5–12 December (lamp light, window light, low sun) | 2.1–6.9 | M9 share 0: with auto white, the same white as 4.25 |
| 12 December 06:08 (taken with M9 auto white on; whites neutral to slightly cyan) | 2.6 | Lamp white decides instead. Two minutes earlier, at 06:06, it gave whites that matched the real M9 tungsten grey in the same scene (a* +3.9 to +5.0, b* +7.0 to +10.4, against +4.4 / +10) |
| 5 December 14:04, outdoors | 11.4 | M9 share 1: the M9 estimator |

## Limits

- **Not checked on the phone:** daylight and the 8–10 band. The M9 estimator has only been checked on real M9 RAW files. Outdoors on a phone, it depends on the phone's daylight calibration and the learned daylight tint.
- **Dim daylight indoors** (window light, EV 3–6) stays with the phone's white, as in 4.25. The M9 estimator isn't used there, because in dim lamp scenes on this phone it removes all the lamp warmth.
- **Bright scenes dominated by one colour** can pull the M9 estimator, as they pull a real M9. One of the 11 real M9 photos, a brick wall, came out 55 mired too cool.
- **The lamp self-check's 10-mired step** and the room results rest on one room and one phone.

## Tests

`M9SceneWhite426Test` (8 tests):

- the M9 share follows scene brightness and complements the lamp white's guard;
- the scene EV prefers the lamp white's reading, with the exposure as fallback;
- dim scenes keep the lamp white exactly (06:06 values);
- bright scenes use the M9 white exactly;
- whatever neither covers is the phone's white;
- in between, it is the three-way log mean;
- sweeping EV 6 to 12 in 0.01 steps, no step moves the white by more than 0.005;
- only auto white is chosen by the scene; presets and Kelvin values are returned unchanged.

The 4.15, 4.19, 4.21, 4.22, 4.24 and 4.25 white balance suites, and the settings and renderer lifecycle suites, still pass unchanged.
