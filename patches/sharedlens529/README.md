# SHAREDLENS529: a lens match can be shared (5.29)

In **Settings → Advanced → Diagnostics and comparisons → Match a lens** there is a new part, **Shared matches**: **Share my matches** writes the owner's lens matches (5.26, 5.27)
to a small file, **Open a lens file** uses such a file from somebody with the same phone model. The app can also bring matches along. In 5.29 it brings none, so nothing changes until
someone opens a file.

## Why

A match belongs to the lens, not to its owner. Until now every owner had to take the two photos. With this one owner per phone model is enough.

## What a lens is known by

By what its camera reports, as since 5.25 (`M10RLensReading518.identity`): pixels, sensor size, colour pattern, black and white level, focal length, aperture, and the calibration of its
model. The name or maker of the phone is neither written nor looked at, so this works alike on any phone.

## What is in the file

```json
{"format": "m9cam-lens-matches", "version": 1, "matches": [
  {"lens": {"model": "<64 hex digits>", "millimetres": 26}, "reference": {"model": "<64 hex digits>", "millimetres": 23},
   "day": {"numbers": [6], "xy": [2], "whiteOff": [2], "whiteStep": [2], "overReadEv": 0.6, "estimate": [6],
           "before": 1.8, "after": 0.02, "doubt": 0.3, "colours": 21},
   "lamp": {}}]}
```

`numbers` is the colour correction, `xy` the light, `whiteStep` and `overReadEv` the white balance and brightness of 5.27, `estimate` the reference's own estimate (5.25, only when
it was switched on). The last four say how good the match was. There are no photos or colour samples, no dates, no name of a phone, and not the fingerprint of the single phone.

**`whiteOff` instead of the white.** Two phones of a model differ a little, and their makers write the difference into each phone (`SENSOR_CALIBRATION_TRANSFORM`). Of everything in a
match only the RAW white depends on it. So the file says how far the white is from the one the lens's own calibration gives for that light, and each phone multiplies its own
calibration's white by that. In the tests, a match made on one phone and opened on another whose channels are up to 6 % stronger or weaker gives the same corrections as a match made on
that phone itself, to 0.0001.

A match cannot be shared from a phone that does not say how it differs from its model; the app then says so.

## Which match is used

1. The owner's own.
2. One from a file the owner opened, for a lens without an own match, or for the kind of light (daylight or lamp) the own match does not cover.
3. One that came with the app, in the same way.

All lenses of a phone have to be matched to the same one. Shared matches to another lens than the owner's own are not used, and matches to different lenses are never mixed. If the
other lens is not one of those measured for the app, it has to be in this phone too: two models may share a telephoto lens behind different main cameras.

Lenses that were measured for the app (5.18, 5.19, 5.21) never use a match.

## What is refused

Files of another kind, damaged ones, ones over 1 MB, and files from a newer version of the format. Single matches with numbers no lens has, or that this app would have refused as a
match itself (what is left over 2, doubt over 1, fewer than 8 colours); the others in the file are still used.

## Records

With **JSON** on, a photo's lens record has `shared529`: `FROM_A_FILE`, `CAME_WITH_THE_APP`, or `OWN+` one of these when the shared match only adds the other light.

## Adding matches to the app

`app/src/main/assets/lenses/shared529.json` has the same format. Matches from files that owners send go into its `matches` list, in a new stage that pins the file
(`patches/exactperf1a/package.py` checks it). Before adding one, look at `after`, `doubt` and `colours`.

There is no download yet. That needs a public place for the file that stays where it is.

## Checks

- `LensShared529Test` (17): a match made on one phone and used on another of the model, in daylight, in lamp light and in between, for all that the three modes ask; what is in the file and what is
  not; what is refused; whose match counts; matches that come with the app; starting the app again, and removing; finding all lenses of a phone.
- `LensShareView529Test` (6): sharing, choosing and opening a file, the list, and the words for every outcome.
- 2,171 unit tests in one process, as CI runs them.

- Reference pictures: 67 M9 and Monochrom, 76 M10-R, none changed.
- 83 faults planted one at a time in the new code, each of which made a test fail.

## Limits

- **Not tried on a phone**, and no real match has been shared yet. The two phones of a model in the tests are simulated.
- Whether phones of one model differ only as much as their makers write into them is an assumption. The difference that is left is not known.
- A file cannot prove how carefully its photos were taken. The app only sees the figures in it.
- Nothing is signed. A wrong file can shift colours within the bounds above; removing it in the same place brings the old colours back.
