# M9Cam 4.40 · Continuous optical zoom

The still-photo wheel, pinch, step buttons, slider and lens shortcuts share a
single zoom position. Small drags track the existing dial. A longer sweep can
reach the other cameras without a second gesture.

The controller resolves the displayed focal length or multiplier to the exact
native ratio reported by the device. At a native stop it requests the matching
camera and uses 1× sensor crop. Between stops it crops the nearest shorter
lens. For example, on a phone with 24, 72 and 99 mm lenses, 72 mm selects the
72 mm camera, 90 mm uses that camera at 1.25×, and 99 mm selects the 99 mm
camera at 1×. Available cameras and focal lengths depend on the phone.

## Controls and upgrades

Use **Shooting controls → Lens lock** or **Settings → Capture → Lens lock**.
Both read the same stored value. With the lock on, zoom stays on the chosen
camera. Direct manual lens selection is still available. Unlocking from the
finder re-evaluates the current position. The older auto-switch setting no
longer restricts still photography, including on upgrades. Its saved value
is retained for video. Digital zoom Off still allows only native stops.

## Handoff

A new physical camera session is required for a change of RAW sensor.
Requests during the existing 250 ms camera settle period can supersede the
next open without restarting that delay. The controller keeps the latest
requested position through a reversal. A brief finder pause is possible.
This version leaves the renderers, RAW size policy and ISZ features alone.

## Device checks

1. Start with Lens lock off on an upgraded installation. Hold a lens button
   and sweep from the widest through the telephoto cameras and back. Repeat
   with a pinch and the step buttons in both label modes.
2. Capture a RAW + JPEG pair at each native stop. Check the camera ID, EXIF
   focal length and digitalZoom361 in the diagnostics. The crop should be 1
   at native stops. Between stops, check the ratio against the shorter lens.
3. Cross two boundaries quickly, reverse while switching and confirm the last
   requested framing wins. Repeat in M9, Monochrom and M10-R.
4. Lock the wide camera and move to a telephoto focal length within its
   digital range. The wide camera should stay active until unlocked.
