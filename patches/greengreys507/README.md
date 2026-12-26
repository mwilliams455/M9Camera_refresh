# M9Cam 5.07 · The green cast switch needs fewer greys in near darkness

Based on 5.06. Version code 27520. No new switch: this changes when **Take out a green cast (test)**
(`pref_m9_green_lean504`, M9 settings, Advanced, Diagnostics and comparisons, off by default) trusts its reading in near
darkness (`M9GREENGREYS507`). M10-R and Monochrom are not touched.

## Why

The switch takes out less when few samples of a photo are near grey: nothing at 5 percent of the brighter half, all of it from
15. The window at night was photographed again with 5.06, from further back (test phone, Xiaomi 15 Ultra, main camera, 50 MP, planned
ISO 2500, EV100 -5.7). The reading was right, 0.233 stops, but only 8.8 percent was near grey, so 0.065 stops were removed. From the RAW:

| White-painted part | Green by the phone's white | Left by 5.06 | Left by 5.07 |
|---|---|---|---|
| Above the left pane | +0.194 | +0.129 | -0.006 |
| Between the panes | +0.208 | +0.144 | +0.008 |
| Above the right pane | +0.200 | +0.135 | 0.000 |
| Left of the panes | +0.213 | +0.148 | +0.013 |
| Ceiling | +0.220 | +0.155 | +0.020 |
| Cornice | +0.191 | +0.126 | -0.009 |

This is the third RAW of that window in one night with the same lean, 0.19 to 0.22 stops.

The 15 percent came from ordinary light. In the dark noise scatters the samples: sixteen RAWs of known scenes, 10 to 99 percent
near grey, darkened to a median of 15, 8 and 4 raw levels (the window has 4) with sensor noise, fall to 5 to 27, 4 to 16 and
0 to 9 percent. The three RAWs of the window have 8.8, 11 and 12.

## What it does

At EV100 -3 and below the correction counts in full from 8.5 percent and not at all up to 6, instead of 15 and 5. Between
EV100 -3 and 1 the limits pass smoothly into the ordinary ones. From EV100 1 up everything is as in 5.06. The limits on size, 0.20
stops at most and nothing from 0.32, are unchanged.

Why not lower: the same scenes with 30 to 90 percent of the frame turned into leaves, grass or teal, and darkened. Nearly full of leaves
they read as 0.2 to 0.3 stops with 5 to 7 percent near grey. With 2 and 6 percent as limits such a photo would lose 0.20
stops of true green. With 6 and 8.5 the worst of 72 loses 0.08 and the average 0.009 (5.06: 0.04 and 0.004).

The frame, computed as in `patches/greendark505/README.md` from the RAW that has a matching photo: a* +1 to +2, b* +5 to +8, so
neutral to slightly warm. M10-R's photo of the same evening: a* -1 to +1, b* +5 to +11.

**With the switch off, no photo changes.** The record in each photo's JSON gains `limits.greysRevision`; `greysNone` and
`greysFull` are the limits that applied.

## Not settled

- Still one place only. Other dark scenes could differ, and the 6 and 8.5 percent sit between simulated leaves and this window.
- In near darkness the viewfinder can still look green, as before.

## Checks

`M9GreenLean504Test` goes from 16 to 18 tests, with this RAW as a case. 40 of 40 planted faults are noticed. The golden renders of
M9 colour, Monochrom and M10-R are unchanged.
