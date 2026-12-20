# M9Cam 4.69 · M9 backlit subject test

Based on 4.68. The package is unchanged and the version code is 27482. This stage changes nothing unless **Backlit subject (test)** is turned on. That switch is in the M9 settings, below Compare yellow fix, and is off by default. It acts only in M9 colour mode with Auto exposure. M10-R and Monochrom are untouched.

## What it does

When a bright background sits behind a darker subject, M9 Auto raises the one capture exposure until the subject reads well, and lets the background go white. There is no HDR, no second frame and no local tone lift. That is what a real M9 does when you meter for the subject.

**Target (B):** the median of the darker 60% of the frame lands at about **47/255** in the final JPEG (45–50). In other words, the frame's 30th-percentile brightness is 47. At that level about 5–15% of the frame may go pure white.

### When it engages

It reads the live M9 meter, the 0 to +2.5 EV bracket the live view already measures. For each step, it now also records three percentiles of the whole frame, unweighted: the 30th, 55th and 90th.

It engages only when all of these hold at the phone's AE level:

- At least 8% of the frame is near white.
- The gap between the bright part (90th percentile) and the dark part (30th) is at least 3 stops, on the M9 tone curve.
- The lift it would apply is at least 0.25 EV.

It must see two agreeing fresh readings before it engages. It then goes straight to the target in one step, with no second confirmation. Once on, it holds through meter gaps of up to 1.5 s. It retargets only after two agreeing readings more than 0.15 EV away. It releases after three ordinary readings, using lower thresholds than to engage (5% and 2.5 stops), so it does not flicker.

### How far it lifts

The meter reads the darker part of the frame brighter than the final photo. The phone's preview stream lifts shadows locally, and the meter does not undo that. On 43 stored photos the over-read was 0.25 EV at the median, but it was larger in bright-background scenes: 0.40–0.93 EV, middle about 0.65. The rule assumes 0.65.

The lift is measured on the bracket step nearest the target. Past +2.5 EV it extrapolates on the inverse M9 curve, which holds steady across the bracket (drift 0.1–0.3 EV over 2.5 EV). The lift is capped at +4.5 EV over the phone's AE reading.

A subject guard stops the lift before the frame's median (55th percentile) would reach 245/255. That way the main area never goes white, only the background.

### Other changes while the switch is on

- **Compensation adds on top of Auto.** Before, any compensation froze Auto ("manual_EV_holds_auto_baseline"). Now the backlight lift is worked out without it, and compensation is added on top. When testing, set compensation to 0 first.
- **The meter keeps running with compensation set.** Before, the live meter paused whenever compensation was not 0. That is why the swing and plant photos had no meter data.
- **No field map needed.** The rule reads the frame percentiles directly, so it works when the 4×6 field map is missing.
- **Tone placement steps aside.** While the backlight owns the exposure, the tone placement that can darken a bright scene by up to 1 EV is set to 0, so it cannot undo the lift.
- **Manual control releases it.** Manual shutter or ISO turns the backlight off.

## Check on stored photos

The rule was run offline over 52 stored M9 sidecars that have the meter bracket. It engages on 4, all with bright backgrounds:

| Photo | Lift with 0.65 over-read | 0.40 | 0.93 |
|---|---|---|---|
| 19 Dec 11:45, lamp behind | +1.00 EV | +0.73 | +1.27 |
| 12 Dec 10:12:19, outdoor sky | +1.17 EV | +0.82 | +1.48 |
| 12 Dec 10:12:34, outdoor sky | +0.77 EV | +0.47 | +1.16 |
| 12 Dec 10:12:28, outdoor sky | +0.53 EV | +0.25 | +0.84 |

For the lamp photo, the model puts the darker 60% at about 43/255 with 2.1% of the frame pure white. Its lowest and highest measured over-reads give 35 and 52. The other 48 photos never engage. That includes the outdoor photo from 12 Dec 12:13, which had only 5% bright area. Lowering the threshold to 5% would catch it, but it would also catch ordinary indoor scenes, so the threshold stays at 8%.

## Limits

- **Over-read varies by scene.** The photo may land about 0.3 EV either side of the target. The sidecar records the predicted level, so test photos can tune the 0.65 figure.
- **Two scenes can't be checked.** The swing and plant photos have no meter data, because compensation was set.
- **The camera can run out.** The real exposure is capped by the phone's ISO and shutter limits, so in dim scenes the full lift may not be reached.
- **It doesn't judge content.** It does not know what the subject is. It lifts the darker 60% of the frame, which in a backlit scene is usually the subject.
- **With the switch off, photos are unchanged.** The sidecar gains three new meter readings per bracket step, and nothing else changes.

## Sidecar

In the M9 Auto exposure decision (`exposurePlan1A` / `renderedAutoPlacement2D` diagnostics):

- Each bracket step has `frameQ30Code`, `frameQ55Code` and `frameQ90Code`.
- `userEvAddsToAuto469` is true when the switch is on.
- `backlight469` is `{"enabled": false}` with the switch off. With it on, it holds:
  - `active`, `state` and `appliedEv`;
  - the `estimate`: lift, guard, gap, bright fraction, bracket step used, the meter percentiles by step, and whether it qualifies;
  - `predictedPhotoDarker60MedianCode` while active;
  - the constants.
- The reason is `backlight469_subject_target` while it owns the exposure. The tone placement reason is then `backlight469_owns_exposure`.
