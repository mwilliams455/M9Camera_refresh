# M9Cam 3.75 photo filenames

New JPEGs and primary DNGs end in the camera selected at the shutter press. The camera picker provides M9, Monochrom and M10-R. Their filename suffixes are `_M9`, `_Monochrom` and `_m10r`.

A paired M10-R photo, for example, is saved as `IMG_20261203_120915_1796299755000_m10r.jpg` and `IMG_20261203_120915_1796299755000_m10r.dng`. A second shot assigned the same millisecond gets `_01_m10r`. The queue gets one stem for the whole exposure.

The Monochrom linear DNG shares its JPEG’s stem. The optional Bayer original uses `_SENSOR.dng`. Existing staged exports finish under their stored names after an update.

Run `python3 scripts/ci/prepare_375.py DEST` to reconstruct the app. The naming regression tests cover all three camera labels, a picker change between shutter and save, concurrent bursts, clock rollback and recovery of Monochrom exports.
