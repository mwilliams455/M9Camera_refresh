# M9Cam 3.91: a photograph's JPEG and DNG report the same ISO

A 50 MP Monochrom photograph at 08:56:18 asked for ISO 2000 at 1/33 s. The 50 MP stream
delivered ISO 800, so 3.90 pushed the RAW to ISO 2000 (`RawSensitivityPush`). The JPEG reported
ISO 2000 and Lightroom showed the DNG as ISO 800, although both carry the ISO 2000 exposure:

| | exposure | ISO tag in 3.90 |
|---|---|---|
| JPEG | ISO 2000 (pushed) | 2000 |
| Monochrom linear DNG | ISO 2000 (built from the pushed render) | **800** |
| M9 colour and M10-R DNG | sensor RAW at ISO 800, BaselineExposure + 1.32 EV | **800** |
| Monochrom sensor DNG (optional) | sensor RAW at ISO 800, **no push** | **800** |

Each DNG took its ISO from the sensitivity the camera result reported. The Monochrom sensor DNG
(`_SENSOR.dng`, saved when the unfiltered DNG is selected) was also written without the push, so it
opened 1.3 stops darker than the JPEG.

An M10-R photograph at 09:43:45 showed the reverse: the JPEG said ISO 250 and the DNG ISO 125.
Photon's `ParseExif.parse()` multiplies the sensor's ISO by its ISO scale, 100 / the camera's
lowest ISO, which is 2 on the 15 Ultra (lowest ISO 50). M9 colour and Monochrom replace that
value with the sensor's ISO; M10-R replaced it only when a push applied, so every other M10-R
JPEG, at 12.5 MP too, reported twice its ISO.

The gallery also showed that DNG as f/1.6299999952316284 and 8.720000267028809mm: a DNG stores
the lens's float values as long rationals, and the gallery printed them in full.

## Changes

- **`RawSensitivityPush.recordedIso`** (ISOTAG391): the ISO a photograph's files record, the
  effective ISO within the 16-bit EXIF field. Without a push it is the sensor's ISO.
- **M9 colour DNG** (and its unfiltered control copy), **M10-R DNG**: with a push, the ISO tag is
  the recorded ISO. The RAW is still stored as the sensor delivered it, with the push in
  BaselineExposure.
- **Monochrom linear DNG**: the ISO tag is the recorded ISO of the push the render used.
- **Monochrom sensor DNG**: saved with the push (BaselineExposure and ISO), like the M9 colour DNG.
- **M10-R JPEG**: the EXIF ISO is always the recorded ISO, never the scaled one.
- **Gallery** (GALLERYNUM391, `ExifNumbers`): aperture and focal length show at most two
  decimals, for a DNG as for a JPEG.
- **Large-RAW checklist rule 12** (`docs/large-raw-renderers.md`, `scripts/ci/large_raw_check.py`):
  a file that adds the push to a DNG's BaselineExposure also records `recordedIso` as its ISO.
  3.90 fails this check.

The sensor's own ISO stays in the photograph's report (`isoPush390.deliveredIso`).

## Unchanged

- Every pixel of every JPEG and DNG, and every DNG's BaselineExposure apart from the Monochrom
  sensor DNG's.
- A capture that received the sensitivity it asked for: the same DNG ISO tag as before, and the
  same JPEG ISO for M9 colour and Monochrom.
- Speed and memory.

## Verification

Run `python3 scripts/ci/prepare_391.py DEST` to reconstruct the app.

- `RawSensitivityPushTest`: the 2000-for-800 capture records ISO 2000; captures without a push
  record the sensor's ISO; the recorded ISO stays within 65535.
- `ExifNumbersTest`: a DNG's 1.6299999952316284 and 8720000267/1000000000 read 1.63 and 8.72;
  JPEG values are unchanged; missing values pass through.
- Large-RAW check: rule 12 passes, and fails on 3.90.

## Still needs a device

- A 50 MP Monochrom, M9 colour and M10-R photograph above ISO 800: Lightroom shows the DNG at
  the JPEG's ISO.
- An M10-R photograph at 12.5 MP and 50 MP below ISO 800: the JPEG and DNG show the same ISO.
