# M10-R Auto white balance: dusk limit 4.59

App logic, not Leica firmware behaviour. It only acts in the app's own M10-R Auto, when the M10-R selector has no usable white and the photo or the live view falls back to the phone's white.

## Why

At dusk the selector often finds no measured white (NO_CANDIDATE) and the app uses the phone's white instead. On three dusk photos taken minutes apart with 4.58, the phone read its white at about 18,600 K and 15,600 K. It rendered a cream house and the pavement almost neutral (house wall a* -2.9, b* -5.6). The one photo where the selector did find a white chose 6,919 K, and the scene stayed blue (a van at a* -8, b* -16). So the same light gave a blue picture or a grey one, depending on which white won.

The selector can't choose a white cooler than D75 (7,504 K) or warmer than its 2,500 K warm check. The phone's white can fall far outside that range.

## Rule

When M10-R Auto uses the phone's white, its colour temperature is held inside the selector's own range, 7,504 K to 2,500 K, measured in mired on the Leica locus. The phone's tint (its distance from the locus) is kept: only the temperature moves. A phone white already inside the range is not changed.

The limited neutral is solved on the camera's calibration and then checked. It must land within 2 mired of the limit and keep the phone's tint within 0.002, or the phone's white is used unchanged. The same rule runs on the photo's fallback white and on the white the live view falls back to, so the two agree.

The selector's whites, manual white balance, the presets and the M9 and Monochrom modes are not touched. The last-resort path, used when no registered peer profile exists for the camera, is also unchanged.

## Measured on the dusk sidecars

With the calibration of a reference DNG from the same phone:

| Photo | Phone white | 4.59 white | Round trip |
|---|---|---|---|
| 15:51:42 car, house | 18,622 K | 7,503 K | 0.02 mired, tint kept |
| 15:53:35 hedge, sky | 15,606 K | 7,502 K | 0.03 mired, tint kept |
| 15:51:14 reindeer, van | selector chose 6,919 K | not involved | |

In a plain DNG render, a surface the phone rendered neutral in those two photos moves from b* about 0 to b* -16 to -18 at mid grey and -23 to -25 when bright. With the selector's 6,919 K it would be -19 to -29. So 4.59 dusk photos come out clearly blue, slightly less blue than a selector dusk photo. All six daytime fallback photos from 4.55 (5,404 K to 6,723 K) are inside the range and unchanged. The golden render's Auto cases use the selector and are unchanged.

## Diagnostics

The photo decision records rangeLimit459: revision, applied, the cool and warm limits in Kelvin, the phone neutral, Kelvin, mired and tint, the status (IN_RANGE, LIMITED_COOL, LIMITED_WARM, INVALID_LIMIT, INVALID_PHONE_WHITE or CHECK_UNAVAILABLE) and, when limited, the target and achieved mired, the effective Kelvin and the effective neutral. The live view's grid check records rangeLimit459 when it applies.

## Not verified

This hasn't been compared with a real M10-R at dusk. It assumes a real M10-R in Auto can't render a white cooler than its selector's D75 end, which follows from the ported selector, not from a camera test. Shade under a clear sky can also read cooler than 7,504 K on the phone. If the selector fails there, 4.59 renders that shade bluer than 4.58 did. Test dusk scenes with a white or grey surface in frame, open shade on a sunny day, and a candle-lit scene (warm limit), and check that the live view and the photo agree.
