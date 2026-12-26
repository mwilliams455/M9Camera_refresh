# M9Cam 5.05 · The green cast switch takes out more in near darkness

Based on 5.04. Version code 27518. No new switch: this changes what **Take out a green cast (test)**
(`pref_m9_green_lean504`, M9 settings, Advanced, Diagnostics and comparisons, off by default) may remove in near darkness
(`M9GREENDARK505`).

## Why

5.04 had no RAW of the scene it was made for, a white window frame at night that looks warm to the eye and came out green.
Now there is one (test phone, Xiaomi 15 Ultra, main camera, ISO 2500, 0.51 s, EV100 -5.5). Its sensor values, with
the black level checked on the darkest parts of the frame (64.2 to 64.3 in all four colours, metadata 64):

| Part of the painted frame | Green left by the phone's white | by the photo's own grey search |
|---|---|---|
| Above the left pane | +0.195 stops | -0.026 |
| Between the panes | +0.215 | -0.005 |
| Above the right pane | +0.208 | -0.012 |
| Below the blind | +0.193 | -0.027 |
| Right frame | +0.206 | -0.014 |

A second RAW, taken 16 minutes later from another angle with the 5.04 switch on, says the same: +0.194 to +0.208 by the phone's white,
-0.013 to -0.028 by the grey search. There 5.04 removed 0.057 stops, as its rule says, and left the frame at a* -5 to -8.

The grey search had it right. For the first photo 5.04 would have removed 0.067 stops: its limit of 0.10, less a little for a lean
over 0.20 and for few greys.

The limit came from ordinary light, where no known surface needed more than 0.09. The dark is different. Lean of the
phone's white against the grey search, in every M9 photo with a record:

| Scene | EV100 | Lean |
|---|---|---|
| Window at night, 25 Dec 00:57 | -5.6 | +0.153 |
| Window at night, 25 Dec 05:09 | -5.6 | +0.175 |
| Window at night, 26 Dec 03:44 | -5.5 | +0.220 |
| Window at night, 26 Dec 04:00 | -5.6 | +0.222 |
| Four rooms, 23 and 24 Dec | 2.1 to 3.7 | +0.021 to +0.089 |

## What it does

At EV100 -3 and below, up to 0.20 stops are removed instead of 0.10 (`DARK_CAP`), and a lean is believed in full up to 0.26
instead of 0.20 (`DARK_FADE_FROM`). Between EV100 -3 and 1 the limits pass smoothly into the ordinary ones. From
EV100 1 up everything is as in 5.04.

Unchanged at any brightness: red and blue are lowered by the same amount, so photos stay as warm as they were; nothing
from 0.32 stops, which is where leaves, grass and teal glass read; less when few samples are near grey; nothing with a flash.

For the photo above that gives 0.145 stops. Its frame, computed from the RAW with M9's matrix and curve (which
reproduces the photo itself to about a* 1.3, b* 3):

| Part | Now | 5.04 | 5.05 |
|---|---|---|---|
| Between the panes | a* -8, b* +14 | a* -5, b* +12 | a* -1, b* +9 |
| Right frame | a* -8, b* +16 | a* -5, b* +12 | a* -1, b* +9 |

M10-R's photo of it: a* -2 to -4, b* +7 to +18. The second photo would lose 0.125 stops: a* -1 to -3, b* +8 to +10, the same
hue as M10-R's. In both, few samples near grey hold the correction back (12 and 11 percent, full from 15).

**With the switch off, no photo changes.** The record in each photo's JSON gains `dark`, `darkRevision` and the limits that
applied.

## Not settled

- One place only: four photos of the same window on two nights. Other dark scenes could differ.
- In near darkness the viewfinder's own reading does not see the lean (-0.02 to +0.02 stops in the same four photos), so the
  viewfinder stays green there and the photo does not. The switch's text says so.
- Real plants, in dim light or in the dark, are still untested.

## Checks

`M9GreenLean504Test` goes from 14 to 16 tests, with the frame's RAW values as a case. 34 of 34 planted faults are noticed.
The golden renders of M9 colour, Monochrom and M10-R are unchanged.
