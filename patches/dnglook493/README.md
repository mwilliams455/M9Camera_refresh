# M9Cam 4.93 · RAWs shot above about ISO 800 at 50 MP keep their Leica look

Based on 4.92. Version code 27506. No new switches. JPEGs, the viewfinder and the sensor data in the RAWs do not change.

## What went wrong

At 50 MP the phone (Xiaomi 15 Ultra, main camera) delivers at most about ISO 800. When the app asks for more, the
photo is brightened by the missing amount and the RAW stores that push in its opening exposure (`BaselineExposure`,
since 3.90, `ISOPUSH390`). The step that embeds the Leica look was never told:

| Photo | Before 4.93 |
|---|---|
| M9, 50 MP, above about ISO 800 | The look was refused: "Unexpected camera baseline exposure". The app kept the plain RAW and showed "Photo save issue". |
| M10-R, 50 MP, above about ISO 800 | The look was embedded, but it cancelled the push, so the RAW opened darker than its JPEG by the missing amount. |
| Photos that received the ISO they asked for | Correct. |

The two known M9 photos asked for ISO 1600; the record of the 23 December one says that the phone delivered 800.
Shooting quickly and free storage had nothing to do with it. 4.78 (`DNGTAGONCE478`) removed an earlier failure of the
same photos and exposed this one.

## The change (`DNGLOOK493`)

The look is sampled from the renderer after the push, so it must cancel only the writer's own default (-0.5 EV for
M9, 0 for M10-R) and leave the push to open the RAW at the JPEG's brightness:

- **M9**: `BaselineExposure` may be -0.5 plus a push of 0 to 4 stops. `BaselineExposureOffset` stays +0.5. Any other
  value, or none, is still refused, and the RAW is restored as before.
- **M10-R**: no `BaselineExposureOffset` is written, because the M10-R writer's default is zero.
- RAWs without a push are byte for byte what 4.92 wrote, apart from M9's random profile name.
- The M9 photo's JSON reports `openingPushEv`.

RAWs that already failed stay without the look. Their sensor data is complete.

## Checks

- `DngLookPush493Test`: pushes of 1, 1.64, 0.32 and 4 stops (capped) for both looks. The reader's brightness must
  match the renderer's lower white level, the look must equal that of an unpushed photo, and the original bytes must
  survive. Its two push tests fail with 4.92's code.
- The 23 December RAW, privately: the look embeds, and the RAW opened with its look and tone curve is 0.08 stops from its JPEG
  in the middle of the frame. Without the push it is 1.9 stops darker.

## The M10-R demosaic does not share M9's repeatability fault

4.92 fixed M9 demosaic tiles that read leftovers of the previous tile. The M10-R copy clears its whole workspace before
every tile (`SCRATCH1A`), so it needs no change: 1,300 synthetic photos in two sizes were identical with 1 and 4
threads. With that clearing removed, the same test found differences (273 of 300 at 634 x 392).
