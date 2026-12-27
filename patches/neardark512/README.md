# M9Cam 5.12 · One brightness limit in near darkness, at 12 MP and 50 MP

Based on 5.11. Version code 27525. M9 mode, and Monochrom mode with **Meter like M9 mode (test)** on. M10-R is not touched. Only scenes
darker than a lamp-lit room change, and on the test phone nothing does at 50 MP.

## What was wrong

The M9 meter (`M9PlainMeter471`, `MonoM9Meter503`) may ask for up to 4.5 stops more than the phone's viewfinder exposes. In near darkness
that end is reached, and it is not the same at both photo sizes, because the phone's viewfinder is not. On the test phone it stops at
ISO 800 for 70 ms at 50 MP, and at ISO 3205 for 70 ms at 12 MP. One window in a dark room, photographed by hand in 5.11:

| | 50 MP | 12 MP |
|---|---|---|
| M9 | ISO 2500, 0.51 s, sharp | ISO 2500, 1.13 s, blurred |
| Monochrom | ISO 3200, 0.40 s, sharp | ISO 3200, 0.80 s, badly blurred |

The scene was the same and the photos a stop apart. Pictures taken by hand for half a second were usable, those for a second were not.

## The limit (`NEARDARK512`)

Auto now also has a limit in absolute terms, 1267 ISO x seconds. That is what 50 MP photos already had: 4.5 stops over ISO 800 for
70 ms, or 0.51 s at ISO 2500 and 0.40 s at ISO 3200. It applies to the M9's plain meter, to its backlight rule and to Monochrom on the
M9's meter.

- **No real M9 to follow here.** Leica gives the M9's meter a range from EV 0 at ISO 160. This limit is reached about a stop and a half
  below that.
- **Exposure compensation** adds on top, so a longer exposure is one dial away. ISO and shutter set by hand are never limited.
- **A tap** in M9 mode was already limited to 2.5 stops, which is the same exposure at 12 MP. A tap in Monochrom still adds its lift to
  the meter's exposure.
- **It only takes lift away.** Auto never goes below the viewfinder's own exposure because of it.
- **Monochrom without the test switch** already gave about the same photo at both sizes and is left as it was.

## The meter's timing

`M9MeterTiming1A` smooths the meter's answer over its last readings, from a reading of its own. Had it been given the limited value,
the photo could drift over the limit while a room darkens, and come out too dark for a moment when a lamp is switched on. So the plan
also carries what was held back (`heldBackEv512`), the timing smooths the full request, and the limit is applied to its answer.

## In the photo's JSON

- M9: `nearDark512 {revision, maxIsoSeconds, meterAskedEv, mostEvHere, limited}` beside the meter's record.
- Monochrom: the same object in the record of the M9's meter.
- The timing's record: `heldBackEv512`, `answerLimited512`.

## Checks

- `NearDark512Test`: the M9 path from the viewfinder's readings to the planned photo and through the timing. Same photo at both sizes;
  lamp light, daylight and M10-R as before; the backlight rule; compensation and hand-set values; a room that darkens, a lamp switched
  on; the timing against one that knows no limit, over 400 random readings; every copy of the plan.
- `MonoM9Meter503Test`: the same for Monochrom, two tests more.
- Of 21 exposure plans from earlier photos of the test phone, only the two blurred 12 MP ones are above the limit.
