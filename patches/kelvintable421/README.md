# M9 Kelvin table (4.21)

This stage adds an optional **M9 Kelvin table (test)** switch to the M9 image settings. It is off by default. It only changes photos taken with a manual Kelvin white balance. With it off, or with auto, a preset or a measured white, M9 photos, their DNGs and the live view are computed exactly as in 4.20.

## What it does

The app's Kelvin white balance has used the textbook (Planckian) light at each Kelvin value. On a real M9 a Kelvin setting means something else. Firmware 1.216 stores each of its 63 Kelvin steps as a pair of positions between two reference lights, and each camera turns a position into gains with a straight line per channel through its own factory-measured reference whites. The presets use the same formula, so on the camera Daylight equals about 5500 K, Cloudy about 6450 K, Shade about 7500 K and Tungsten about 2850 K. The trace is in `research/detail1a/WB_GAIN_AND_MAPPING.md` (section "Preset and Kelvin white balance").

With the switch on, a Kelvin value takes the light the M9 means by it. The 63 lights (`M9KelvinTable421.java`) put the firmware positions through the same camera the app's presets come from (darktable's M9, whose preset gains the firmware formula reproduces to within 0.00013) and the M9 DNG colour matrices, so presets and Kelvin values line up as they do on the camera. The lights are stored as CIE xy. Each phone turns them into its own gains with its own colour calibration, as it already does for the presets, so the table works the same way on any phone.

The saved setting is unchanged (`KELVIN:5600` and so on); only the light it stands for changes. The live view's white balance cache is keyed on the light actually used, so flipping the switch updates the screen. The shutter snapshot freezes the switch with the other M9 settings, and the sidecar records it as `m9KelvinTable421` with `m9KelvinTableRevision`.

## What changes in a photo

For the same scene and Kelvin value, switch on against switch off, a mid grey moves by:

| Kelvin | Light the M9 means | Grey, on vs off |
|---|---|---|
| 2000 K | 1947 K, Duv −0.003 | a* −5.6, b* +8.5 |
| 2200 K | 2141 K, Duv −0.003 | a* −4.1, b* +5.0 |
| 2400 K | 2334 K, Duv −0.002 | a* −3.0, b* +2.5 |
| 2800–3000 K | 2720–2908 K | within 1.7 |
| 3500 K | 3365 K | b* −2.9 |
| 4000 K | 3813 K, Duv +0.002 | a* +0.6, b* −4.0 |
| 5000–8000 K | 4654–6909 K, Duv +0.002 to +0.003 | a* +0.9 to +1.3, b* −4.5 to −4.9 |
| 10100–13100 K | 8274–9900 K, Duv +0.003 | a* +1.6 to +2.0, b* −5.0 to −5.2 |

So from about 4000 K up, photos come out about 5 b* less yellow, which is the amount by which the app rendered a grey the M9 would have rendered neutral. Around 2800–3000 K, where the tungsten preset sits, little changes. At 2000–2400 K photos come out greener and more yellow.

## Limits

- **Which camera:** each M9 has its own reference whites, so each M9's Kelvin lights differ a little. The table uses the camera the app's presets already use, so presets and Kelvin values agree. The 2009 LensTip camera and the firmware's fallback reference whites give the same direction: in all three the M9's light reads lower in colour temperature than the label above 4000 K (5000 K reads 4655–4886 K, 13100 K reads 9890–10430 K), with a slightly green tint (Duv +0.003 to +0.008). This table's camera sits near the warm end of that range.
- **The lowest steps** (2000–2600 K) lie below the warmer reference light (about 3400 K), so they are extrapolated, and the DNG matrices are held at their illuminant A values there. They are the least certain part of the table.
- **What it can't fix:** a phone whose own colour calibration is off still renders any light (preset, Kelvin or table) through that calibration. Auto white balance is not changed; that is traced separately.
- **Not tested on a phone** yet: whether the table looks better than the textbook light on a real scene depends on the phone's calibration.

## Regression coverage

`M9KelvinTable421Test` (6 tests):

- the table has every Kelvin step and rises in colour temperature;
- with the switch off every Kelvin value keeps the textbook light and the same cache identity;
- with it on the firmware light is used, the saved value is unchanged and the identity differs; presets, auto and measured whites ignore the switch;
- each preset sits between the firmware Kelvin steps the camera puts it between (Tungsten 2800–2900 K, Daylight 5400–5600 K, Cloudy 6400–6600 K, Shade 7400–7600 K);
- the shutter snapshot freezes the switch, and other render modes stay on auto;
- a phone's own calibration turns a table light into its own gains.

`M9WhiteBalance415Test` (7) and `M9LampWhite419Test` (12) pass unchanged. The golden renders use auto white balance with the switch off and must stay pixel-identical to 4.20.
