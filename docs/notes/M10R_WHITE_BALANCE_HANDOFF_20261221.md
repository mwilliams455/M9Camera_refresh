# M10-R white balance and colour: handoff, 21 December 2026

> **Update, 22 December 2026:** the cause was found and 4.81 (`patches/m10rwhitefix481/README.md`) saves a
> fixed version next to each photo. The phone-to-M10-R translation used one red number for every light; lamp
> light needs a lower one than daylight. The selector's jumps in mixed light are averaged out. 4.82
> (`patches/m10rwhitedaylight482/README.md`) gives daylight its own number, 1.55, and takes the middle answer
> instead of the average, because 4.81 turned low sun yellow. First phone
> run, three photos: the phone's 25 answers equal the computer replay's and take under 0.1 s; window light comes
> out less green (white box a\* -4.3 to -2.7); with a lamp and a window together (about 4,400 to 4,700 K) the fix
> changes little or nothing, because the two reds blend to about the old number there. Still open: how firm 1.55
> is, and phone pairs under lamps only and outdoors. From 4.85 (`patches/m10rwhitebalance485/README.md`) the
> fix is the photo itself, its DNG and the live view, and the second JPEG is gone. The rest of this note is the
> state before that.

No solution was coded after the first 4.80 photo. This note records what that photo showed, what is
still unknown, and the investigation steps to run before any further build.

## Exposure, separate from white balance (22 Dec)

A very dark M10-R photo with a window behind the subject (11:23:39) was an exposure fault, not a white balance one.
The live meter drops the Multi-Field brightening once 4 % of the preview is blown out. 4.83 adds an optional backlit
exposure and records the metering decision in the JSON file (`patches/m10rbacklight483/README.md`).

## Where things stand

| Version | What | Where |
|---|---|---|
| 4.79 `4.79-m9-queue-keepalive` | More photos wait when memory allows; saves finish after leaving the app. Built by the other session. | `patches/queuekeep479`, branch `claude/beautiful-albattani-evtqgr` |
| 4.80 `4.80-m10r-white-test` | M10-R white balance test (A, B, C), off by default; switch in M10-R mode under Settings, Advanced, Diagnostics and comparisons. Built on 4.79. | `patches/m10rwhitetest480`, branch `claude/inspiring-goldberg-ayzent`; CI run 50809229350 passed; artifact `M9Cam-4.80-installer` |

Neither is merged to `main`. The earlier white test build that was also called 4.79 (switch only on the M9 settings
screen) is retired; its stage folder was removed.

## The user's verdict

On the first 4.80 photo the user is "not sure they look like M10-R". Asked what, they said: **a bit of both (the
warmth and the overall look: skin, contrast, saturation) and the magenta cast.** The goal stays faithful to the
M10-R, with faults in the port, or in the firmware behaviour it reproduces, fixed where evidence shows a fault.

## First 4.80 photo

`IMG_20261221_140718_1797862038511_m10r`, 4.80, M10-R Auto, lamp-lit living room, EV100 2.75, ISO 1000, 1/25 s.
A white radiator, a pale grey-blue wall and a grey carpet are in frame; the subject is the back of a hand.

From `rendererDiagnostics.m10rPhotoWhiteBalance.whiteTest480` (tint positive on the magenta side):

| | Kelvin | Mired | Tint (uv) | Raw neutral R / G / B |
|---|---|---|---|---|
| A, the selector (applied; 4.53 warm check verified 2,829 K) | 2,829 | 353.5 | −0.0009 | 0.601 / 1 / 0.313 |
| Phone white (`SENSOR_NEUTRAL_COLOR_POINT`) | 2,774 | 360.5 | +0.0057 | 0.628 / 1 / 0.364 |
| B, A's temperature with the phone's tint | 2,829 | 353.4 | +0.0057 | 0.615 / 1 / 0.371 |
| C, lamp weight 1 and dim weight 1, so the phone white | 2,774 | 360.5 | +0.0057 | 0.628 / 1 / 0.364 |

CIELAB of the saved JPEGs (sender-downscaled copies, 1659 × 2212, sRGB, D65), patch means:

| Area | A | B | C |
|---|---|---|---|
| White radiator | L 73, a +2.5, b +1.1 | a −3.5, b +14.2 | a −3.9, b +12.4 |
| Grey-blue wall | L 66, a +1.2, b −8.3 | a −5.2, b +3.6 | a −5.5, b +2.0 |
| Grey carpet | L 50, a +3.7, b −4.9 | a −2.2, b +6.3 | a −2.7, b +4.8 |
| Black sleeve | L 6, a +1.6, b −2.3 | a 0.0, b +0.8 | a 0.0, b +0.5 |
| Back of hand | L 40, a +13.5, b +17.8 (hue 53°) | a +10.0, b +28.0 (hue 70°) | a +9.2, b +26.7 (hue 71°) |

Readings:

- **A** renders the white radiator neutral and the other greys neutral to cool, with a small, steady magenta lean
  (a\* +1 to +4). This matches the 1.60 replay figures in M10rCamera
  (`experiments/wb-guard-160/README.md`: Leica white gave white surfaces a\* +1.2 to +3.8 under lamp light).
- **B and C** move every neutral about 12 to 14 b\* yellower and 5 to 6 a\* greener. Neither is a candidate default.
- **The phone's own white is not the true white under these lamps.** Rendered neutral, it leaves a white radiator at
  b\* +12. In the 1.60 replays it left white surfaces anywhere from b\* −2 to +7. M10rCamera's earlier statement that
  the phone white agreed with white surfaces under tungsten within 0.04 stop does not hold for this photo. C was
  built on that statement.
- **At lamp temperatures, "tint" is mostly a yellow–blue change, not green–magenta.** CIE check: at 2,829 K a white
  balance 0.0066 uv off the Planckian locus on the magenta side renders a white object at a\* −7.6, b\* +14.2 (Bradford
  adaptation, Krystek locus). B moved the radiator by a\* −6.0, b\* +13.1, so the selector's colour model behaves as
  colour science predicts. Borrowing the phone's tint can't remove a magenta cast at these temperatures without
  turning the picture yellow.

Small fault found: the sidecar records the extra files as `…_B_PhoneTint.dng` and `…_C_LampNeutral.dng`. The files
themselves are `.jpg`, because the save step swaps the extension. Only the record is wrong
(`M10RWhiteTest480.name` is given the DNG path; record the JPEG name instead).

Also received in the same upload: sidecars for two M9-mode photos at 13:13 (`IMG_20261221_131334…`,
`…131339…`). They were taken under different, daylight-like light (phone neutral 0.39 / 1 / 0.62) and were not
used.

## What real M10-R files say about grey balance

From `docs/notes/LEICA_REFERENCE_CHARTS.md`:

- **foto-now.de, the camera's own JPEG, studio light:** greys neutral with a faint cool-green lean, a\* −1 to −2.5,
  b\* −1 to −2.4.
- **Shutterbug, very warm indoor lamp, auto white left as shot, rendered in Camera Raw (Adobe Standard):** Camera Raw
  reads 2,450 K, tint −2; greys come out a\* +3 to +4, b\* −5 to −10.

So under lamps a real M10-R's own white choice may also leave greys slightly magenta and cool, much as A does. That
is one Camera Raw render, not an in-camera JPEG. **Whether A's magenta under lamps is a port fault or the M10-R's
own behaviour is not settled.** Settle it before changing anything.

## Investigation steps, in order

### 1. Is the magenta under lamps Leica's or the port's?

- Find real M10-R photos under household lamp light where the camera chose the white: the camera's own JPEG, or a
  DNG with its AsShotNeutral.
  - M10rCamera's genuine-file list, `experiments/wb-scene-inputs/exposures.csv` (14 captures, for example
    `L1000931.DNG` ISO 4000 f/2.4 1/45 s and `L1001137.DNG` ISO 640 f/1.4 1/90 s), may include indoor scenes. The DNGs
    are not in git; find where that session kept them.
  - The session network already allows these hosts for M10-R samples: `www.stevehuffphoto.com`,
    `www.vieribottazzini.com` and the `blogspot` image hosts.
  - Check every candidate's metadata first; the 4.30 lesson was that a Lightroom render can pass for the camera's own.
- Measure a\*/b\* of whites and greys in each. For a DNG, also render its AsShotNeutral through M10-R mode's own
  renderer offline (the replay path), so the comparison uses Leica's rendering, not Adobe's.
- **Decision rule:** if in-camera M10-R greys under lamps sit at a\* +2 or more, A's lamp magenta is faithful and
  stays, unless the user decides to depart from the M10-R. If they sit at a\* ≤ 0, it is a port fault: go to step 3.

### 2. Measure the magenta lean across conditions

- Collect every M9Cam M10-R Auto photo that has a white or grey surface, with its JPEG and `M10R_PRIMARY.json`;
  DNGs where possible. Cover daylight and shade, not only lamps; the 1.60 data had no daylight case.
- For each, record:
  - from the sidecar: selector mired and tint, phone mired and tint, EV100, and the route
    (`route449`, `warmAuto453`, `daylight454`, `mixedLight458`, `display455.grid456.leica464`);
  - from the JPEG: a\*/b\* of the white surfaces.
- The question: is the a\* lean constant (a fixed offset between the selector's model and this sensor's raw), does
  it depend on colour temperature, or only appear under lamps?

### 3. If it is a fault, find where it comes from

The selector works in Leica's model; its white reaches the phone's raw through the phone's calibration. Candidates:

- **The Xiaomi Camera2 colour matrices and CameraCalibration** (in every `DEVICEPORT1A` / `SOURCECAL1A` sidecar),
  which turn the selected chromaticity into a phone raw neutral.
  - Compare with the Cobalt profile for the same camera (`forensics/XIAOMI_MAIN_NATIVE_VS_COBALT_SOURCECAL_v1.json`).
  - For Planckian lights from 2,500 to 6,500 K, compute the raw neutral each model predicts.
  - The gap between them along green–magenta, at each temperature, is a candidate offset.
- **The learned or fixed source scales:** `sourceScaleRGB`, `photoScale458` and `m10rAutoCalibration465`. Check what
  each did on the 21 December photo.
- **The Leica locus table itself**, at the warm end.

A rough pointer from the 21 December A/B/C triple: a linear fit of radiator a\*/b\* against the three raw neutrals
says removing a\* +2.5 at constant b\* needs neutral R/G about 5% higher and B/G about 1% higher. Two of the three
differences are nearly parallel, so the fit is poorly conditioned: use it for direction only. The phone's R/G
(0.628) sits close to that estimate; the phone's B/G does not. A red-channel discrepancy between the selector's model
and this sensor is worth checking first.

Any correction must be a perceptual green–magenta shift (a\* only). Neither the uv tint axis (step above) nor the
phone's white can be used directly.

### 4. Warmth

- Ask the user which scenes look too warm or too cool, and get those sidecars.
- The most likely remaining warm case is a lamp-lit room with **no white surface**. The selector then falls back to a
  preset (4.64), which the notes say renders lamp light strongly orange. The 21 December photo had a white radiator,
  so it did not test this.
- Also check warm LED rooms and mixed light (lamp plus window or TV).
- Reference: Shutterbug's M10-R removed nearly all of a very warm lamp's warmth (step 1 data).

### 5. Overall look: skin, contrast, saturation

- Prior evidence:
  - From M10-R raw, the M10-R Standard renderer matches Leica's own JPEGs at 1.02 ΔE76 average (ten real files).
  - The foto-now grey scale tone matched.
  - So the renderer itself is not the suspect.
- The suspects are the phone side: the Xiaomi-to-M10-R colour translation (the phone's built-in matrices and the
  Cobalt profile disagree substantially) and exposure.
  - The Alchemy simulation's sensor difference was only 0.7 to 1.7 ΔE, so it does not explain a visible difference.
- Get from the user one or two real M10-R photos they consider typical, ideally of skin, and compare skin hue and
  chroma, contrast and saturation with A.
  - A's skin here: hue 53°, chroma 22.
  - 1.60 notes saw skin hue as low as 29° with the Leica white.

### 6. Housekeeping for the next build

- Fix the `.dng` names in the `whiteTest480` record.
- Retire or rework B and C. C's premise failed; B's tint transfer is wrong at lamp temperatures. Any new variant
  should come out of steps 1 to 3, as a perceptual a\*-only shift of measured size.

## What to ask the user for

- JPEG, `M10R_PRIMARY.json` and DNG for each scene. The DNG allows offline re-rendering.
- Scenes:
  - a lamp-only room with nothing white in frame;
  - a warm LED room;
  - mixed lamp plus window light;
  - daylight and shade, each with a white or grey object in frame (paper, a wall, a grey card).
- Any real M10-R photos they own or trust, with their source.
- Session uploads are not kept after the session. The user should keep their originals.

## Evidence and calculations

- **Photo measurements:** the user's three JPEGs and the 4.80 sidecar of 21 December. Patch rectangles are in the
  session record. The photos themselves are not committed (private).
- **CIE tint check:** Planckian locus at 2,829 K from Krystek's approximation; WB offset of ±0.0066 along the locus
  normal; Bradford adaptation to D65; CIELAB.
- **1.60 replay:** `mwilliams455/m10rcamera`, `experiments/wb-guard-160/README.md`.
