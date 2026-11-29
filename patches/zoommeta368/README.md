# M9Cam 3.68 zoom metadata

The 3.67 zoom pane is the parent. A digitally zoomed photo now says how it was framed, in the
JPEG's EXIF and in the colour RAW, for both the colour and Monochrom profiles. Pixels, exposure
and native code are unchanged.

## JPEG EXIF

- `FocalLengthIn35mmFilm`: the framed picture's 35 mm equivalent, the lens's equivalent
  (36 mm / sensor width x focal length, the figure on the lens buttons and the zoom wheel)
  times the digital zoom. A 50 mm wheel preset on the 24 mm lens records 50. Every photo
  now carries it; before 3.68 the tag was empty.
- `DigitalZoomRatio`: the digital zoom, only for a zoomed photo (e.g. `208/100`).
- `FocalLength` stays the lens's real focal length.

`M9ZoomMetadata368` computes both; `ParseExif` writes them when set, so other save paths are
unchanged.

## Colour DNG

A zoomed colour DNG records the zoom as a centred `DefaultCropOrigin` / `DefaultCropSize`
(relative to the ActiveArea), the same `M9Zoom1A.centredCrop` the Monochrom DNG has used
since 3.61. Every RAW pixel stays in the file. `M9DngProfileWriter.embedDefaultCropInPlace`
appends the two tags to the unpublished staging DNG after the Leica profile, with the same
append-only transport and roll-back as the profile. If the crop cannot be written, the
uncropped RAW is published and the photo's diagnostics say why (`dngCrop368`). An unzoomed
DNG is byte-for-byte unchanged.

## Build

```sh
python3 scripts/ci/prepare_368.py "$STAGING"
```

`verify-m9cam-current.yml` builds, tests and packages the newest version on the branch, so it
builds 3.68 without a workflow of its own. New suites: `M9ZoomMetadata368Test` (4) and
`M9DngCrop368Test` (5).
