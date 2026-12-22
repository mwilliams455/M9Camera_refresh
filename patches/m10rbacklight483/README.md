# M9Cam 4.83 · M10-R backlit subject exposure, and a record of the M10-R exposure

Based on 4.82. Version code 27496. M10-R mode only. One new switch, off by default. With it off, photos, DNGs
and the live view are the same as 4.82.

- **Switch:** *M10-R backlit subject exposure (test)*, on the M10-R settings screen under Advanced, below the
  white balance fix. Key `pref_m10r_backlight483`.
- **Record:** `exposure483` in the M10-R JSON file, written whether the switch is on or off.

## Why

An indoor M10-R photo with a bright window behind the subject came out very dark (22 Dec 11:23:39): the darker
60 % of the frame sat near 0.019 linear, and 8 % of it was blown out.

M10-R Multi-Field metering can brighten the phone's exposure by up to 0.75 EV. For this photo it would have asked
for the full 0.75. But the live meter drops all brightening once 4 % of the preview is blown out
(`M10RLiveMeterTiming162.followPlan`, state `clipped_phone`). A window behind someone does that. The JSON file did
not record any of this, so the cause is read from the code and the photo's RAW grid, not from a log.

## What the switch does

When at least 4 % of the frame is blown out and its darker part is still too dark, the one exposure is raised until
the darker 60 % (its median, the 30th percentile of the 352 meter cells) reaches 0.05 linear green. The window goes
white. There is no HDR and no local brightening. The viewfinder shows it and the photo uses the same level.

| Limit | Value |
|---|---|
| Starts | 4 % blown out, at least 0.25 EV to gain, three agreeing readings over at least 0.16 s |
| Stops | below 2.5 % blown out or bright enough, for 0.45 s; at once after a pan to something much brighter |
| Most it adds | 2.5 EV over the phone's exposure |
| Subject guard | the frame's 55th percentile stays under 0.35 linear, about 205 of 255 |
| Applies to | Auto exposure with Multi-Field. Not centre-weighted, spot or full manual |

Exposure compensation adds on top, and turning it does not restart the rule. The Auto ISO maximum and slowest
shutter still limit the photo. In low light they can stop it reaching the target.

It is like the M9 rule (`M9BACKLIGHT470`) with one difference. The M9 rule also starts when nothing is blown out but
the frame is far darker than its brightest part. That would lift the oven photos of 21 Dec, a dark kitchen with one
lit sheet of paper, by several stops. This rule needs a blown-out area.

**This is a practical aid, not known Leica behaviour.** How a real M10-R would expose the same scene is not known.

## Evidence for the numbers

- **Target.** The 22 Dec 11:18:12 RAW, re-exposed on a computer and rendered by the shipping M10-R code. The level of
  the darker 60 % in the finished picture:

  | Extra exposure | Linear, 30th percentile | Picture, 30th percentile |
  |---|---|---|
  | none | 0.016 | 16 |
  | +0.75 EV | 0.026 | 25 |
  | +1.25 EV | 0.037 | 36 |
  | +1.75 EV | 0.053 | 51 |
  | +2.25 EV | 0.074 | 71 |

  So 0.05 gives about 48. The M9 rule's target, 47, came from real M9 photos.
- **Which scenes.** The rule run on the RAW meter grids recorded with 18 M10-R photos of 21 and 22 Dec: it starts for
  the window photo (+1.40 EV) and for none of the lamp, oven, paper, window-light and ordinary room photos. One
  photo in low sun (22 Dec 10:12:56) is close: +0.67 EV if the preview clips at half the RAW's range, otherwise nothing.

## The record

`exposure483`, for every M10-R photo that writes a JSON file:

- `exposureFrom`: `viewfinder_frame`, or `latest_camera_result` when no exactly matched frame had been drawn. A
  `latest_camera_result` photo has neither the Multi-Field correction nor the backlit one.
- `meteringMode`, `manualExposure`, `userEv`, `phoneCompensationEv`.
- `phoneExposureNs`, `phoneIso`: the preview frame. `photoExposureNs`, `photoIso`: chosen for the photo, before any
  bracketing step.
- `meterState`: which rule set the viewfinder. `clipped_phone` means a blown-out area.
- `meteringCorrectionAskedEv`, `blownShare`, `brighteningDroppedForBlownArea`.
- `liftInPhotoEv`: everything added beyond exposure compensation, after the ISO and shutter limits.
- `backlight483`: switch, state, and the viewfinder readings the rule used. Present with the switch off too.

## Not verified

- Not tried on the phone. The scenes above used RAW grids; the rule reads the preview.
- The preview shows shadows brighter than the RAW holds them. The allowance for that, 0.28 EV plus 1.6 EV times the
  blown-out share, was measured for the M9 look, which asks the phone for the same preview curve. The record holds
  what is needed to measure it for M10-R.
- A bright lamp or stage light covering 4 % of a dark scene also starts the rule, up to 2.5 EV.
- With 50 MP selected the camera's results arrive too late for the live meter. Neither correction works there.
- The ISO and shutter numbers on the M10-R screen come from the phone's own exposure. They do not show this lift,
  or the Multi-Field one. The JSON file does.

## Tests

- `M10RBacklight483Test`, 14: starting, stopping, limits, compensation, phone exposure changes, panning, gaps in
  readings, and scenes that must not change.
- `M10RBacklightViewfinder483Test`, 7: the real viewfinder meter from preview cells to the shutter's exposure, with the
  switch off and on, the record, and the switch's place in the menu.
