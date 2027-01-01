# DNGCORNERS554: the M9's RAW opens with the corners of its photo (5.54)

An M9 photo takes only a part of the phone's correction for dark corners: about a quarter on the main camera and the ultra-wide, so that the corners stay a little darker, as a lens leaves them. The DNG beside it carried the whole correction. It opened brighter than the JPEG, a little in the middle and much in the corners.

5.51 put this right for the M9+. Now the M9's file is written the same way: the correction with the photo's share of the brightening, and with all of its colour.

- **The sensor data are as before**, and so is everything else the camera wrote. Only the correction beside them (`OpcodeList2`) is written again. A RAW editor applies it when it opens the file.
- A photo that has all of the correction leaves the file alone: telephoto lenses that hardly darken, and photos with **Even out dark corners** (5.45).
- The photo's record says the share (`cornerShare551`, until now for the M9+ only).
- The JPEGs do not change, and nor do files that are already saved.

## Measured

DNGs of 19 photos from the phone, rendered by a small reader written from the format's definition, against the JPEGs of the same photos. Average difference in levels of 255, from the middle to the corners:

| Lens | before, middle | before, corners | now, middle | now, corners |
|---|---|---|---|---|
| Main camera | +4 to +13 | +22 to +68 | +0.4 to +0.7 | +0.2 to +0.4 |
| Ultra-wide | +11 to +13 | +35 to +57 | +1.1 to +2.5 | +1.0 to +1.3 |
| 72 and 99 mm | -0.1 to +4.2 | +0.1 to +3.5 | the same | the same |

Six of them were also written again by the app's own code and read back: the same numbers, and the camera's bytes unchanged.

No RAW editor was available to try.

## The other modes

- **M10-R**: photo and file both have the whole correction.
- **Monochrom**: its file holds a picture that has the correction in it already, with the photo's share.

## What is left

**Lens falloff**, a setting of the M9 and M9+ that darkens the corners further and is off by default, is in the JPEG only.

## Tests

The whole suite in one process: 2,767 tests. New is `M9DngCorners554Test` (three tests: the M9's share and colours and the untouched sensor data, the M9+ keeping its own, a photo with all of the correction). 14 faults planted one at a time are all caught. `M9PlusDng551Test` checks the same as before; one test and the class comment have new names, because they spoke of the M9's old files.
