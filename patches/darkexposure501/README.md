# M9Cam 5.01 · Dark scenes get a real exposure in M10-R and Monochrom

Based on 5.00. Version code 27514. No new switches. M9 photos are those of 5.00 apart from the version and the time.

## The fault (`PHONEBOOST501`)

At 50 MP the phone's viewfinder stops at about ISO 800. In dimmer light its automatic exposure goes on brightening the
finished frame instead (`CONTROL_POST_RAW_SENSITIVITY_BOOST`, 100 = none). A RAW photo gets none of that. M10-R and
Monochrom took the phone's ISO × shutter time as the whole metered exposure and removed the brightening from the
viewfinder, so that part of the exposure was lost.

The same dark room with a bright window, three photos within 13 seconds (25 December, 5.00):

| | Photo | Centre-weighted brightness | The same mode in ordinary scenes |
|---|---|---|---|
| M9 | ISO 2500, 0.475 s | 0.184 | 0.12–0.24 |
| M10-R | ISO 1250, 0.039 s | 0.009 | 0.11–0.15 (0.41 for a pale wall) |
| Monochrom | ISO 2000, 0.028 s | 0.009 | 0.08–0.11 |

(Gaussian centre weight of a quarter of the short side, linear light of the JPEG.)

## What a real Leica does

- It does not brighten a dark photo afterwards. In A mode with Auto ISO the meter's exposure is met by raising the ISO
  to its maximum while the shutter would be slower than Slowest speed, and then by a slower shutter (M9 body firmware
  1.216, `patches/autoisorule359`; the M10-R solver has the same order).
- The aim does not fall with the light. Two of the 30 real M9 JPEGs behind the 0.122 level of `patches/m9meter471` are
  floodlit towers at night on Auto: ISO 1600 for 2 s and ISO 160 for 22.6 s (`docs/notes/M9_LENSTIP_2009_SAMPLES.md`).
  The level scatters by 0.16 EV over all 30.
- M9 mode has followed that rule since 4.74, which is why its dark photo was right.
- For the M10-R's and the Monochrom's own levels in the dark there is no real photo in the project. Here they are held at
  the level the app gives them in ordinary light.

## The rule

The photo gets the part of the phone's brightening beyond 2×: 4× adds 1 EV, 16× (the most seen) adds 3 EV, 4 EV at most.

- **Up to 2× nothing changes.** Ordinary rooms at 50 MP already sat at their normal level: a Monochrom photo at 1.95× was
  0.1 EV from the reference of its placement. Counting everything would have made ordinary rooms up to a stop brighter.
- **The dark room above** comes to the level of the mode's other photos: through the M10-R's own centre-weighted mask its
  RAW measured 0.012, and 0.098 with the 3 EV; six ordinary 50 MP photos measured 0.058–0.149.
- **Photo, viewfinder and white balance agree.** The viewfinder is multiplied by the same amount, and the M10-R's
  viewfinder white is chosen for the brightness the photo will report.
- **On top of it, as before:** exposure compensation, metering modes, the Auto ISO maximum and slowest speed, the M10-R
  backlit subject test (the larger of the two, not the sum) and the Monochrom scene and tap assists, which now start from
  the counted exposure.
- **Not affected:** ISO and shutter both set by hand; M9.

At 50 MP this phone delivers at most about ISO 800. A higher ISO is made up when the photo is rendered (`ISOPUSH390`),
so with a high Auto ISO maximum a dark photo is brighter but grainy. A lower maximum gives a slower shutter instead.

## The M10-R JPEG's details (`JPEGDATE501`)

`DateTime` was the moment the file was saved, and `DateTimeOriginal`, `DateTimeDigitized` and the 35 mm focal length were
missing. All three dates are now the moment of the photo, and the 35 mm length is there, as in M9 and Monochrom.

## In the photo's JSON

- M10-R: `exposure483.phoneBoost501` with the phone's brightening and the EV counted.
- Monochrom: `phoneBoostCountedEv501` in the exposure plan.

## Checks

- `M10RPhoneBoost501Test`: the real viewfinder meter and shutter with the dark room's numbers; ordinary boosts; exposure
  compensation; the phone trading shutter time for brightening; one or both controls set by hand; white balance.
- `MonoPlanObservationTest`: the same through the real Monochrom plan, with the scene and tap assists.
- `PhoneBoost501Test`, `M10RPhotoDate501Test`.
- 18 deliberate faults in the app code: all are noticed by those tests.
- The brightness on the phone has not been measured yet.
