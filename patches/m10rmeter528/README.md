# M10RMETER528: M10-R mode gets a light meter of its own (5.28)

A test switch, off by default: **Settings → Advanced → Diagnostics and comparisons → Meter like a real M10-R (test)**, shown in M10-R mode. With it off nothing changes.

## Why

M10-R mode has followed the phone's automatic exposure, with a few corrections on top. That exposure belongs to the phone's software and is different for every
lens and every phone. So a lens match (5.26, 5.27) could make colours and white balance agree in M10-R mode, but not the brightness. It is also not how the
camera meters: a phone judges the scene, keeps white things white and leaves dim rooms dim. A Leica averages the light and brings it to one level.

## What the camera does

How bright the middle of the RAW is, as a share of full scale (linear green and all channels alike, a Gaussian weight with a quarter of the short side), in one public
domain RAW per camera from raw.pixls.us, all in aperture priority with centre-weighted metering, exposure compensation taken out:

| Camera | Level |
|---|---|
| M10-R | 0.124 |
| M10 | 0.115 |
| M (Typ 240) | 0.115 |
| What M9 mode has aimed at since 4.71 | 0.122 |

So M10-R mode gets M9 mode's weight and level. One photo per camera is little. The three agree within 0.11 stop.

## How it works

1. **The viewfinder decides the exposure.** The 22 by 16 light readings that M10-R mode takes of the live picture are averaged with that weight and brought to the level. A new level
   counts when it is more than 0.15 stop away and a second reading agrees. The meter takes the place of Multi-Field and centre-weighted metering. Spot metering and manual exposure
   stay as they are, exposure compensation adds on top, and **M10-R backlit subject exposure (test)** may still raise the result.
2. **The photo's own RAW settles the rest.** A phone's live picture is brighter than its RAW by an amount that depends on scene and lens: 0.2 to 1.6 stops in four M10-R photos. The
   app allows for a part of it. Before the photo is developed, the RAW's green is averaged the same way, and what is missing to the level is added in development, 2 stops at most.
   JPEG, RAW file, noise reduction and the ISO in the file all go by it (`RawSensitivityPush`, in use since 3.90). A RAW that is bright enough stays as it is, the app never darkens it.

The second step is what makes lenses agree: the level is measured on the light each lens recorded, on any phone and without a match.

Near darkness has the same bound as the other modes: no more light than ISO 800 at 70 ms, 4.5 stops up (`NearDark512`). Nothing looks at highlights, or at day and night, because the camera does not.

The level travels with the photo's settings, so the second step does not depend on **JSON** being saved. With JSON the record says what happened: `exposure483.meter528`, with what
the meter asked for, the RAW's level as exposed, and what was added.

## What it changes

Twenty-five M10-R photos taken with the phone's own exposure, none with compensation, and how far this meter would have moved them:

| | Photos | Stops |
|---|---|---|
| Darker | 11 | −0.03 to −0.94, white paper or card in most |
| Brighter | 14 | +0.11 to +2.39, dim rooms, a dark oven, a dark subject beside a bright window |

As taken, their level runs from 0.024 to 0.234, more than three stops. With this meter all are at 0.122.

White things get darker, as with the camera, where one dials in compensation for snow or paper. Dim rooms get brighter and show more grain. That is a matter of taste, so it is a switch.

## Not checked

- **No photo has been taken with it yet.** The figures above are worked out from saved photos.
- No second lens has been tried.
- The viewfinder shows the level the meter aims at, not what the RAW turns out to need. The two should agree; no photo has shown it yet.

## Checks

- `M10RMeter528Test` (20): weight and level, the bound in the dark, when a new level counts, compensation, spot metering, readings that stop, the photo's RAW with every colour order, the limits of what is
  added, the record, the setting, and the places in the app that have to ask the meter.
- `M10RBacklightViewfinder483Test` (12, five new): the live meter through the real viewfinder code: in place of both averaging modes, on a spot, with compensation and the backlight rule, switched off, and switched off while in use.
- `M10RRawSaveTest` (11, one new): a real save without JSON is settled by its RAW.
- Golden M10-R render: 76 pins, two of them new. A photo that needs a lift gets it, one that is bright enough is the same picture as without the meter. No earlier picture changed.
- 2,148 unit tests, and 59 faults planted one at a time in the new code, each of which made a test fail.
