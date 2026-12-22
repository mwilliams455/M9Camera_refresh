# M9Cam 4.84 · M10-R live meter at 50 MP

Based on 4.83. Version code 27497. M10-R mode only. One new switch, off by default. With it off, photos, DNGs and
the live view are the same as 4.83.

- **Switch:** *M10-R live meter at 50 MP (test)*, on the M10-R settings screen under Advanced, below the backlit
  subject exposure. Key `pref_m10r_fullres_meter484`.
- **Record:** `exposure483` in the M10-R JSON file gains `delivery484`, switch on or off, and `latePair484`.

## The problem

With the 50 MP RAW stream configured, the 15 Ultra reports a preview frame's result 0.27 to 0.46 s after the frame
(12.5 MP: within 33 ms). M9 mode has waited for it since 4.75 (`M9LatePair475`). M10-R mode did not:

- The viewfinder read its 22 x 16 meter grid about eight times a second at 50 MP too. Each grid was dropped after
  0.1 s, because its frame's result had not arrived.
- So the live meter had no reading. The Multi-Field correction (up to 0.75 EV), the 4.83 backlit rule and the M10-R
  live white balance never ran. The photo used the phone's exposure plus the compensation dial.

## What the switch does

A grid that has waited 0.1 s joins a short queue (`M10RLatePair484`) and waits up to 1 s for the result with its
exact sensor time. It then goes to the same three places as at 12.5 MP: the live meter, the backlit rule and the
live white balance. The viewfinder shows the metered level and the photo takes the same one.

- **Own result only.** The phone's exposure can change between a frame and the newest result. A grid is decoded with
  its own frame's exposure, gains and curve, or not at all.
- **Compensation.** The live meter restarts on every dial step. Waiting grids survive that, so the correction is
  missing for about 0.07 s and not 0.4 s. A different camera, look or metering mode drops them.
- **No extra viewfinder readings.** The grids were already being read.
- **Photo white balance.** The M10-R daylight step (4.54) can carry its strength from the viewfinder to the photo. At
  50 MP it never had one to carry; with the switch on it can, as at 12.5 MP. It moves red or blue by at most 1/8 stop.

## Speed

Simulated at 30 frames a second with results 0.36 s late: from opening the camera on a backlit scene, the picture
starts to brighten after 1.0 s and is settled after 1.2 s. Those are the rule's own three agreeing readings plus the
wait. After a pan away from the window, the level lets go within 1.5 s.

`delivery484` measures whether the wait itself can be shortened. Android may send parts of a result early. For one
frame in eight it records when the exposure first arrives, when everything needed to decode a grid has arrived, and
when the complete result does, each against the frame's start and its drawing. `framesWithEarlyExposure` above zero,
with `everythingToDecodeAfterDrawMs` well below `resultAfterDrawMs`, means the meter could use the early parts.

## Not verified

- Not tried on the phone. The lag is taken from earlier phone measurements; the tests simulate it.
- While the phone's own exposure is changing, the 50 MP viewfinder is drawn with an older result, so its brightness
  can be off for up to half a second. That is the same as before.
- After a quick pan from a window to a bright wall, a photo taken within about a second can be too bright.
- The limits of the backlit rule in 4.83 apply here too.

## Tests

- `M10RLatePair484Test`, 6: waiting, matching, order, expiry, what drops the queue, and the delivery record.
- `M10RFullResMeter484Test`, 10: the real viewfinder meter with results 0.36 or 0.46 s late, to the shutter's exposure.
  Same lift as at normal resolution, switch off as in 4.83, a changing phone exposure, the compensation dial,
  panning away, response time, live white balance and the switch's place in the menu.
- Deliberately broken copies fail them: a grid decoded with the newest result, and a queue emptied by the dial.
