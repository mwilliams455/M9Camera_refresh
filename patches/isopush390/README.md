# M9Cam 3.90: render a photograph at the sensitivity it asked for

At 50 MP, exposure compensation seemed to do nothing on M9. The preview brightened at +1, and
the 12.5 MP photograph brightened too, but the 50 MP photograph came out as if no compensation
had been set.

The two photographs' reports show why. Both asked the camera for ISO 2500 with AE off:

| | 12.5 MP (07:45:04, +1 EV) | 50 MP (07:43:48, +1 1/3 EV) |
|---|---|---|
| requested | ISO 2500, 10.7 ms | ISO 2500, 19.1 ms |
| delivered | ISO 2500, 10.7 ms | **ISO 801**, 19.1 ms |
| render intent (planned 2.06 / 2.79) | 2.06 | **0.89** |

With the module that unlocks it, the 50 MP stream delivers at most about ISO 800. The shutter is
as requested, so the RAW holds the light of the planned exposure, recorded at a third of the gain:
1.6 stops dark. The M9 renderer reads the user's intent from the exposure the camera delivered,
and its tone bound lets the meter move the picture by at most half a stop, so the photograph
came out at about the neutral exposure. The dark 50 MP photograph of 06:27:01 (3.87, which
failed to save) was the same: ISO 2500 requested, 801 delivered.

Monochrom and M10-R render the RAW's brightness as it is, so their 50 MP photographs above
ISO 800 came out dark by the whole shortfall. M10-R's report already showed it
(`deliveredMinusRequestedEv`) without correcting for it.

## Changes

- **`RawSensitivityPush`** (ISOPUSH390) compares the sensitivity a manual request (AE off) asked
  for with the sensitivity the result reports. When the camera delivered less, by more than a
  sixth of a stop, it gives the push (requested / delivered, at most 4 stops) and the white level
  that reads the RAW as if the requested sensitivity had been delivered: the signal is multiplied
  by the push and clips where the sensor would have clipped at that ISO. It also gives the
  effective ISO, the noise profile scaled to match (S x g, O x g^2) and the DNG BaselineExposure
  to add.
- **M9 colour**: the production core normalises with the pushed white level, for the still and
  for its exposure-placement candidates. The render intent, the noise cancellation and colour
  trial noise profiles, and the sharpening ISO follow the push. The JPEG's EXIF ISO is the
  effective ISO.
- **Monochrom**: the production core normalises with the pushed white level; sharpening uses the
  effective ISO; the JPEG's EXIF ISO is the effective ISO. The linear DNG is built from the
  render, so it follows.
- **M10-R**: the renderer normalises with the pushed white level and details for the effective
  ISO. The JPEG's EXIF ISO is the effective ISO.
- **DNGs** (M9 colour, Monochrom RAW, M10-R): the RAW is stored as the sensor delivered it, and
  the push is added to BaselineExposure, so Lightroom opens it at the exposure the JPEG shows.
- **Large-RAW checklist rule 12** (`docs/large-raw-renderers.md`, `scripts/ci/large_raw_check.py`):
  a file that normalises a photograph's RAW takes its white level from `RawSensitivityPush`.
  3.89's three renderers fail this check.

## Unchanged

- A capture that received the sensitivity it asked for (every 12.5 MP photograph in these
  reports, and every automatic-exposure capture): the same white level, ISO, noise profile, EXIF
  and DNG, byte for byte. The golden render's pinned hashes are unchanged.
- The capture itself: the shutter, aperture and requested ISO are as planned, so the light the
  sensor collects is the same; only the gain after readout differs.
- Speed and memory: the push changes one number per render.

## Verification

Run `python3 scripts/ci/prepare_390.py DEST` to reconstruct the app.

- `RawSensitivityPushTest`: the 50 MP shortfall (2500 asked, 801 delivered) is read as ISO 2500
  with a white level of 371 for 1023; captures that got what they asked for, more than they asked
  for, automatic exposure, a shortfall within a sixth of a stop and missing values are untouched;
  the push is capped at 4 stops and keeps at least 16 codes above black; the noise profile scales
  with the push; the request and result are read from Camera2, with the result's own request
  when none is given.
- Golden render: for M9 colour and Monochrom, the chart from a RAW that received a third of the
  sensitivity it asked for, pushed, matches the chart delivered as requested within 1 code value
  per patch, and is clearly darker without the push.
- Large-RAW check: rule 12 passes, and fails on 3.89.

## Still needs a device

- A 50 MP M9, Monochrom and M10-R photograph at ISO 2500 and +1 EV: the same brightness as the
  12.5 MP photograph of the same scene, and its DNG opening at that brightness in Lightroom.
- Noise at 50 MP above ISO 800: the RAW is pushed after readout, so shadows are somewhat noisier
  than a sensor that reached the ISO itself.
