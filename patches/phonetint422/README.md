# Phone tint correction (4.22)

This stage adds an optional **Phone tint correction (test)** switch to the M9 image settings. It is off by default. It only changes photos taken with a white balance preset or a Kelvin value. With it off, or with auto, lamp white or a measured white, M9 photos, their DNGs and the live view are computed exactly as in 4.21.

## Why

Presets and Kelvin values are stored as the colour of a light (CIE xy). Each phone turns that colour into its own gains through its own published colour calibration. If that calibration reads ordinary light as too green or too magenta, every preset and Kelvin value renders a grey with that tint.

The test phone's calibration does: its own RAW greys, put through its calibration, read lamps at Duv +0.0205 to +0.0207 (three room photos, 3243–3375 K), mixed light at +0.023 and window daylight at +0.037. Real lamps sit on the Planckian locus and daylight about +0.003 above it; the same method on 11 real M9 RAW files gives −0.003 to +0.006. So the phone's calibration leans about +0.02 to +0.035 green. That is why Tungsten and Kelvin settings looked green on it. Details are in `research/detail1a/WB_GAIN_AND_MAPPING.md` (section "Auto white balance: final limit, and the phone's tint").

The phone's own auto white balance is not affected: its reading already includes the lean, so it lands within about 0.004 of the room's greys.

## What it does

**Learning** (always on in the M9 live view with auto white balance, whether or not the switch is on; it changes no output):

- Each live frame whose auto white has settled offers the phone's reading. The reading is turned into a light (colour temperature and Duv) through the same calibration the presets use.
- A reading is kept at most every 10 seconds for each camera calibration, and only when the light changed by 5 mired or 0.002 Duv, or two minutes passed. One long scene cannot outweigh the others.
- Readings below 2000 K, above 12000 K or more than 0.06 Duv from the locus are ignored.
- What is stored is the lean: the reading's Duv minus where real light of that colour temperature sits (0 up to 4000 K, rising to +0.003 at 5000 K and above).
- Leans are kept separately for warm light (4500 K and below) and daylight, the last 48 of each, for each camera calibration (a hash of its reference illuminants and matrices, so each lens of a multi-camera phone learns on its own). They are stored in the app's own preferences.

**Correcting** (switch on, preset or Kelvin white):

- A kind of light counts as learned after 12 readings. The lean is the median of its readings.
- With both kinds learned, the lean is interpolated in mired between the two medians, and held at the nearer one outside them. With one learned, that one is used. With none, nothing changes.
- The lean is limited to −0.02 to +0.05.
- The preset or Kelvin light is moved by the lean along the locus normal before it goes through the phone's calibration. So a real light of the preset's colour, which this phone reads that much greener, renders neutral.

The learned readings at the moment of the shutter are frozen with the photo. The live view's white balance cache is keyed on them, so the screen follows the photo. The sidecar records `m9PhoneTint422` (false when off; otherwise the calibration key, samples and medians per kind of light, the applied lean and the light before and after) and `m9PhoneTintRevision`.

## What to expect

- **On the test phone:** most of the green should go from presets and Kelvin values once both kinds of light are learned. For example, Kelvin 3300 in the test room left a grey at a* −14, b* +27; moved by +0.019 it is a* −1.4, b* +1.3.
- **On a phone whose calibration is accurate:** the learned lean is close to zero, so little changes.
- **It needs use first:** 12 readings in each kind of light. Moving the camera around a scene, that takes about two minutes of auto white balance under lamps and two in daylight. Pointed at one unchanging scene it takes about 25 minutes, because a repeated reading is only kept every two minutes. Until then the switch changes nothing for that kind of light.

## Limits

- **Colour temperature errors are not corrected,** only tint. The test room's meter read 2750 K, while the phone's calibration reads it as about 3300 K. If the meter is right, the Tungsten preset in that room would go from too green to slightly too blue.
- **The lean is learned from the phone's auto white,** not from greys. If a phone's auto white deliberately leaves a tint (some keep lamp light warm or slightly green), that is learned as part of the lean.
- **Mixed or unusual light** (LED, fluorescent, coloured walls) is learned as it reads, so a phone used mostly under green-leaning fluorescent light learns a greener lean than its calibration has.
- **Not tested on a phone** yet. The learning hook runs on each live frame, reads only frame metadata, and on most frames stops at the 10-second check.

## Regression coverage

`M9PhoneTint422Test` (8 tests):

- locus maths: Planckian lights read Duv 0 at their temperature; CIE D65 reads about 6504 K, Duv +0.0032; moving a light by a Duv is read back;
- learning recovers a +0.02 lamp lean and a +0.035 daylight lean through a phone calibration, only after 12 readings, and keeps calibrations apart;
- the 10-second, change and two-minute rules; implausible readings are ignored; at most 48 readings are kept;
- with the switch off every white keeps its light, gains and cache identity;
- with it on, presets and Kelvin values (including the 4.21 table) get the lean for their colour temperature and the same gains as the light the phone would read; auto, lamp white and measured whites are untouched; nothing changes before anything is learned;
- one learned kind of light, and the limits;
- the shutter snapshot freezes the switch and the readings; a damaged store means no change;
- the stored readings round-trip and damaged stores are rejected.

`M9KelvinTable421Test` (6), `M9WhiteBalance415Test` (7) and `M9LampWhite419Test` (12) pass unchanged. The golden renders use auto white balance with the switch off and must stay pixel-identical to 4.21.
