# M9 auto white, set once (4.25)

Auto white balance with the lamp white is meant to be the setting left on. This stage makes it the default and stops the lamp white's worst mistake.

## One-time setup

The first time 4.25 starts, M9 white balance is set back to **Auto** and **M9 lamp white** is turned on (`MigrationManager`, flag `m9_auto_set425`).

- **New installs:** they get the same setup.
- **Afterwards:** any choice made later, such as a preset, a Kelvin value or lamp white off, is kept; the setup never runs again.
- **Unchanged:** nothing else changes. The look switches, phone tint and the 4.24 M9 auto white keep their values.

The lamp white is also on by default in the settings screens, and loses "(test)" from its name.

## Lamp white self-check

Phones leave some warmth under lamps. So when the lamp white reads lamp light correctly, its reading comes out warmer than the phone's own auto white. A frame filled with one coloured surface, such as pale blue walls, pulls the lamp white's grey search cooler instead. Adding the M9 lamp warmth on top of that turns the photo orange.

So the lamp warmth is now weighted by how much warmer the lamp white's reading is than the phone's, in mired:

- **Same or cooler:** none. The photo keeps the phone's white, and the reason is `estimate_cooler_than_phone`.
- **Between 0 and 10 mired warmer:** partial, rising smoothly.
- **10 mired or more warmer:** full.

The phone's light is read through the same calibration as the estimate. If it can't be read, the check is skipped, as before.

The check runs inside the shared lamp white decision, so photos and the live view both get it. Daylight, bright scenes and the 4.20 fade are unchanged. The sidecar records `selfCheck425` under `m9LampWhite419`: revision `M9LAMPCHECK425`, the phone's light, how much warmer the reading was, the full-trust step and the trust used.

## What it was checked against

Every lamp-lit photo with a lamp white reading so far, decided by this stage's code with the phone's own calibration:

| Photo | Lamp white reading | Phone's reading | Reading warmer by | Result |
|---|---|---|---|---|
| 18:51 (looked right) | 3168 K | 3521 K | +31.6 mired | Unchanged, full warmth |
| Room RAW p0638 (looked right) | 3240 K | 3520 K | +24.6 mired | Unchanged, full warmth |
| Room RAWs p0817, p0822 (looked right) | 3336–3377 K | 3639–3682 K | about +25 mired | Unchanged, full warmth |
| 19:26 (orange, walls misread) | 3961 K | 3770 K | −12.8 mired | Phone's white |

At 19:26, with the phone's white, the photo is no longer orange. It is still warmer and slightly more yellow-green than a real M9 would leave it, because the phone's own reading was pulled cooler by the walls too.

## Limits

- **Evidence:** the 10-mired step rests on five lamp scenes from one room and one phone.
- **Phones that fully correct lamp light:** on a phone whose auto white removes all lamp warmth, a right lamp white reading would come out about the same as the phone's. The check would then keep the phone's white, so that phone loses the M9 lamp warmth rather than risking orange.
- **When the phone is fooled too:** if the phone's reading is also badly wrong, the check can't tell.

## Tests

`M9LampCheck425Test` (7 tests):

- the trust ramp;
- a reading cooler than the phone keeps the phone's white;
- a reading warmer keeps the full warmth;
- a reading just warmer keeps part of it;
- daylight and bright scenes are unchanged;
- the setup runs once and then keeps the user's choice;
- the check's values are recorded.

The 4.15, 4.19, 4.21, 4.22 and 4.24 white balance suites still pass unchanged.
