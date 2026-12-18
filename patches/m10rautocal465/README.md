# 4.65: learned phone-to-M10-R translation for lenses without a registered one

Built on 4.64.

## What changes in photos

- **A lens with a registered translation:** nothing. Photos, DNGs and live view are identical to 4.64. The sidecar records what the lens has learned so far (`m10rAutoCalibration465` for the reading, `autoCalibration465` for the state, with `use: REGISTERED`).
- **A lens without one:** 4.64 left it on the camera's own Camera2 matrices. Through those, the ported selector almost never finds a measured white, so the photo kept the phone's white. 4.65 learns a translation for the lens from the phone's own auto white in daylight. Once it is ready, the selector, the phone-white fallback and live view use it exactly as they would use a registered one (`profileId: auto_calibration_465`, `source: LEARNED_465`, `use: LEARNED`).

Until a lens is ready, it behaves as in 4.64.

## How it learns

- **Readings.** Each reading is the phone's converged, unlocked auto white (`SENSOR_NEUTRAL_COLOR_POINT`) in M10-R Auto. Two sources:
  - live view, at most once every two minutes per lens;
  - each saved photo, at most every 10 s, taken after that photo's colour is final. A photo never changes its own colour.
- **Daylight only.** A reading is kept only if, through the lens's own matrices:
  - the matrix weight is below 0.15 (about 5,600 K and above);
  - it is at most 8,000 K;
  - its tint is within 0.08;
  - both scale channels are between 0.5 and 2.5;
  - the corrected white is not at either end of the 2,000 to 20,000 K search.
  
  Dusk (11,000 K and above) and lamp light are not kept.
- **The scale.** A reading's scale moves the phone white onto the nearest point of the M10-R locus table. This is the same search as 4.62's Option C, at full strength (`M10RCamera2C.nearest`).
- **Ready.** The lens is ready after 5 readings spread over at least 10 minutes, so one scene or one burst cannot decide. Its translation is the median of the readings, per channel.
- **Storage.**
  - The newest 40 readings per lens are kept, for the 8 most recently used lenses.
  - Lenses are told apart by the sensor fingerprint already used for registered translations; no names, brands or IDs are stored.
  - The store is saved in preferences under `m10r_auto_calibration465`. A damaged or foreign value starts empty.
- Nothing per phone ships with the app.

## What a phone white can and cannot teach

- **Only green–magenta.** A phone white shows only the part of a matrix error that pushes it across the locus (green to magenta). The part along the locus looks like a slightly different light. So the learned translation trusts the phone's own temperature reading.
- **No per-light correction.** Readings under lamps are not used. On a synthetic camera whose error is the same under every light:
  - the nearest-locus scale under a lamp still comes out different from daylight;
  - the daylight scale is the closer of the two to the true error;
  - the daylight scale still fixes the tint under the lamp to within 0.004.
  
  A per-light correction would follow the shape of the locus, not the phone. The phone's two matrices already follow the light between daylight and lamp, so one scale is used for every light.
- **No joint fit.** One scale that puts every reading on the locus at once was tried on 13 readings from the test phone. It ran off to a scale that would read daylight scenes as about 2,900 K, while still keeping every reading on the locus. The temperature part is not determined by phone whites.
- **Registered stays in charge.** Through that phone's registered translation, the same 13 readings sit close to the locus (tint −0.0065 to +0.0018). So the registered translation agrees with the phone whites on the part they can check, and it can carry the temperature part as well. That is why a registered translation always stays in charge.

## Replay: 19 photos from the test phone

- **Shipping behaviour on that phone (registered):** identical to 4.64.
- **The learned translation alone**, as the store would have learned it from the other 18 photos:

| | Registered (4.64) | Learned alone |
|---|---|---|
| Strict candidates | 14 of 19 | 13 of 19 |
| Measured white found | 17 of 19 | 17 of 19 |

Compared with the registered translation, the white each photo is balanced to, seen through one fixed translation (more mired = balanced for a warmer light = a bluer picture):

| Photos | Learned alone vs registered |
|---|---|
| 11 daylight photos | 12 to 17 mired bluer (two 32 to 35) |
| 4 lamp-lit rooms | 3 to 17 mired bluer |
| 3 dusk photos | 19 to 23 mired bluer |

One photo is not ready in this replay: without it, the other daylight readings span under 10 minutes.

Which of the two is closer to a real M10-R is not shown by these photos.

## Correction of earlier numbers

The 4.62 Option C replay and the first 4.65 prototype read `rendererDiagnostics.sourceSensorNeutral` as the phone's white. That field is the white the app chose. The phone's own white is `m10rWhiteBalanceProbe1D.sourceSensorNeutral`, which equals the inverse of the delivered Camera2 gains. The two differ for 9 of the 19 photos. Everything above uses the phone's own white. The corrected Option C row of the 4.64 README is noted there.

Some earlier comparisons were made in each translation's own Kelvin. That scale is not an image measure, because the translation changes what a Kelvin value means. The tables above compare whites through one fixed translation.

## Diagnostics

- **`m10rAutoCalibration465`** (photo): the reading, with:
  - `status`: `KEPT`, `NOT_DAYLIGHT`, `TOO_SOON`, `AWB_NOT_CONVERGED`, `MISSING_NEUTRAL`, and so on;
  - the phone's Kelvin and tint;
  - the full scale.
- **`autoCalibration465`**, in the selector output, the calibration trial and the live view check:
  - `status`: `LEARNING` or `READY`;
  - the number and time span of daylight readings;
  - the learned scale;
  - `use`: `REGISTERED`, `LEARNED` or `NONE`.

## Tests

`M10RAutoCal465Test`, 16 tests, all synthetic (a camera made from the M10-R's own matrices with a known row error):
- a daylight reading puts the white on the locus;
- the daylight scale fixes lamp tint;
- why lamp readings are not used;
- the range limits;
- `nearest` equals Option C's proposal at full strength;
- not ready until 5 readings over 10 minutes;
- median robustness;
- live view and photo intervals;
- lenses kept apart;
- ring and lens limits;
- the store round trip and damage;
- a registered translation stays in charge;
- 4.64 treats a learned scale as calibrated.

`M10RLeica464Test` (from 4.64) now runs under Robolectric. Five of its tests failed on CI because the selector reads each profile's colour temperature from `Converter.sStandardIlluminates`, an Android `SparseIntArray`. A plain JVM unit test, with `returnDefaultValues = true`, gets 0 from that table, so the source profiles were rejected (`UNKNOWN_DUAL_ILLUMINANT_TEMPERATURE`). 4.64's own CI run was cancelled before its tests finished, so 4.64 never showed the failure. The local harness had a stand-in table with the same values, which hid it. The app on a phone was not affected. No test was changed apart from its runner.

## Not verified

- On a phone without a registered translation. None has been tested. There the learned translation's temperature is the phone's own reading.
- Live view learning on a device.
