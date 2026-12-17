# M10-R Auto white balance: indoor mixed-light guard 4.58

App logic, not Leica firmware behaviour. It runs in the live preview and on the bound RAW grid of each captured photo, after the 4.52 to 4.55 checks, and only in the app's own M10-R Auto.

## Why

In a dim room lit by lamps plus a cooler second light (a TV, a window or a kitchen doorway), the M10-R selector can choose a near-daylight white from weak evidence while the phone's own white for the same frame is much warmer. On a 4.56 photo of such a room the selector chose 5242 K with 21 of 31 measured weight, the phone's white sat 98 mired warmer (3460 K) on the same calibrated model, and none of 4.52, 4.53, 4.54 or 4.55 applied. Neutral surfaces came out yellow (a wall at b* +7.6, blinds at +21.6).

## Rule

Move the selector's temperature toward the phone's white when all of these hold:

- the scene is indoor-dim: full weight up to EV100 6, fading to none at EV100 7, below the 4.54 daylight range;
- the selector's measured support is weak: the 4.55 allowance, full up to 80% measured weight and none from 95%;
- the phone's white is more than 15 mired warmer than the selector's, ramping to full weight at 30 mired.

The move is half the difference times both weights, at most 40 mired. The selector's own tint is kept: only the temperature moves, and the phone's tint is never borrowed. Both whites come from the same calibrated physical camera model and are split on the Leica locus. A phone white that is cooler or close is ignored: the guard can only warm the picture.

The guard does nothing when 4.52 refined the white, 4.53 chose a warm candidate, 4.54 proposed a daylight weight or 4.55 applied shade. The neutral is solved on the camera's calibration and then checked: it must be warmer, within 2 mired of the target and keep the selector's tint, or the selector's white is kept.

On the 4.56 room photo's DNG the guard reaches its 40 mired cap and moves the white from 5242 K to 4333 K on the app's scale. In a plain DNG render the wall goes from a* +2, b* +5 to a* 0, b* -3 and the window blinds from b* +19 to b* +8. The door photo taken 45 seconds earlier is unchanged: its phone white is cooler than the selector's and its support is strong. The golden render's Auto cases are unchanged: the daylight and tungsten phone-white independence cases run at EV100 7.38, and the warm case is refined by 4.52.

## Diagnostics

The photo decision and the live grid check record mixedLight458: status, applied, EV100, brightness and support weights, measured and total weight, phone neutral, selector and phone mired, their difference, the selector tint, the shift, target and achieved mired and the effective Kelvin. The live view evidence reads `GRID_MIXED458 shift=N` while the guard is moving the white. The photo log line adds `mixed458=` with the status.

## Not verified

This has not been compared with a real M10-R in mixed indoor light. A room where the selector's cooler white is right and the phone is too warm, such as dim window light, would be pushed warmer, by at most 40 mired. Test the sofa room with the TV on, the same room with lamps only, a room lit by a window at dusk, and a white door or wall that 4.52 can use. Verify that the live view and the photo agree.
