# M9Cam 5.13 · A steady live view on Auto white balance (M10-R)

Based on 5.12. Version code 27526. M10-R's viewfinder on Auto white balance, and two lines of the viewfinder's text in every mode.
Photos, Tungsten and the other presets, M9 and Monochrom pictures are not touched.

## What was wrong

In a 20-second recording from the test phone (5.11, lamp-lit room) the M10-R live view flashed 14 times. Each flash lasted one camera
frame, about a stop darker and without the M10-R look: it was the phone's own picture. It only happened on Auto, never on Tungsten.

The viewfinder's text gave the cause away. It went back and forth between `AF-C · LOCK` with `AWB`, and `AF-C` with `AWB · 3350K`. The
second pair is what the app writes when a camera record does not confirm Auto white balance; the same records had no focus state
either. About six records in ten were like that. For each, the viewfinder did what it does when Auto is switched off:

1. A record that confirms Auto starts a colour table with M10-R's own white, about four times a second.
2. The next record that does not confirm it cannot use that table. Nothing else is ready, so the phone's plain picture shows.
3. A few milliseconds later a table with the phone's white is ready, and the picture settles on that until step 1.

That predicts a flash with no colour step before it in six cases of ten; the recording has nine of fourteen. It also means that Auto
was mostly **not showing M10-R's own white**. In the single frames that had it, the same radiator is less yellow: b\* 13 to 15 instead
of 18 to 20. So the viewfinder on Auto is now a little cooler than before. How well it then agrees with the photo is for the phone to
show; the photos of that session are of another room.

What those records say exactly, nothing or something else, cannot be told from a recording. So both are handled, and counted.

## What changed (`LIVEWHITE513`)

- **A record that leaves the white balance mode out** no longer counts as "not Auto". The request for that very frame asked for Auto.
- **A record that says something else** no longer takes the look away. The last look stays as long as the camera, the settings and the
  request are the same and it is under a second old. After half a second of such records and none that confirms Auto, they are believed
  and a table with the phone's white is made, without a flash in between.
- The same holds for exposure compensation changed on such a record.
- **The white balance text** shows the white that is on screen.
- **The focus text** (`FOCUSREADOUT513`) keeps the last state for up to a second when a record leaves it out, or says "inactive" while
  continuous focus runs. In single focus "inactive" is a real answer and is shown.

A kept look sets no exposure and is never taken as evidence for a photo's white, as before.

## In the photo's JSON

`exposure483.liveRecords513`: `records` since the camera opened, how many had `whiteModeMissing`, `whiteModeOther` (and
`lastOtherWhiteMode`), `whiteLocked`, `focusModeMissing`, `focusStateMissing`, `focusInactive`; then `framesWithLook`,
`framesLookKept`, `framesPlain`, the reasons for those, and `flashes`: plain frames right after one with the look.

## Checks

- `M10RLiveWhite513Test`: the recorded mix of records through the real drawing step, for records that leave the mode out, name another,
  or report a lock. Every frame has the look and M10-R's own white. With 5.12's rules put back the plain frames return. A long run of
  other answers, other settings, a preset, compensation, and the counts.
- `FocusReadout513Test`: the focus text.
