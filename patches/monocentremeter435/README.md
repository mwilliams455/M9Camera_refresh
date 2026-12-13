# Monochrom meters centre-weighted like the M9 body in 4.35

Parent: **4.34-mono-meter-level** (27434). Candidate: **4.35-mono-centre-meter** (27435). It
changes which part of the frame the phone's AE meters in Monochrom mode. The plan, the meter
timing, the renderer and the colour modes are unchanged. No native library changes.

## Why

The real M Monochrom (2012) is built on the M9 body and meters the way the M9 does. M9 colour
has metered with centre-weighted AE regions since 3.51 (`M9CENTREMETER351`), behind the
`pref_m9_centre_metering` switch. Monochrom kept the phone's whole-frame metering.

An M9-then-Monochrom pair of the same backlit scene (inside a bus, bright window, 12:42, 7 s
apart) shows what that costs:

| | M9 colour | Monochrom (4.34) |
|---|---|---|
| Capture | ISO 50, 1/50 s | ISO 50, 1/145 s |
| Phone AE exposure time | 10 ms (centre-weighted) | 4.03 ms (whole frame) |
| Gap to M9 | | −1.53 EV, of which −1.31 EV is metering |

Tones (L*), M9 colour against Monochrom as taken, and Monochrom estimated at M9's exposure
through the Standard curve:

| | M9 | Monochrom | Monochrom at M9 exposure |
|---|---|---|---|
| Hat, grey band | 43 | 17.5 | 45 |
| Pom-pom | 45 | 23 | 54 |
| Teal coat | 26 | 14 | 37 |
| Blue rail | 24 | 13 | 35 |
| Red sign | 21 | 7 | 23 |
| Window | 60% clipped | 99% clipped | 100% clipped |

The darker Monochrom exposure did not save the window; it only darkened everything inside.

## What changes

- **Monochrom always meters centre-weighted**, with no setting: the same nested regions as
  M9 colour (70/45/20% of the frame, weights 200/300/500).
- **An explicit standard metering mode still wins** (`getAeMeteringStd() != -1`), as in M9
  colour.
- **M9 colour is unchanged**: it still follows `pref_m9_centre_metering`.
- The live view, the photo, tap metering and AE lock all use the same regions, because they
  go through `CaptureController.m9CentreMeteringActive()` and `applyAeMeteringRegions`.
- `M9CentreMetering1A` gains the four-argument `effectiveMode` and `active` with a Monochrom
  flag, and `MONO_REVISION` = `MONOCENTREMETER435`. The three-argument forms are unchanged.

## What does not change

- The Monochrom plan: placement assist (lift up to +0.5 EV within the live highlight budget,
  pull-down only for a bright centre), user EV, the M9 Auto ISO rule, Slowest speed.
- The placement assist never pulls down for highlights; with no headroom it only blocks its
  lift. So the brighter base from centre-weighting stays in backlit scenes.
- Meter timing (`MONOMETERLEVEL434`), every renderer, M10-R. No golden render pin changes.

## What to expect

- **Backlit and window scenes come out brighter.** In the 12:42 scene the phone's base rises
  about 1.3 EV and the placement lift likely drops from +0.5 to 0, so about +0.8 EV over that
  plan (about +0.5 EV over the photo as taken, which was 0.28 EV over plan).
- **Evenly lit scenes barely change.**
- **M9 colour may still be 0.5 to 0.7 EV brighter in such scenes**, because its own tone
  placement lifts further than Monochrom's.

## Limits

- One pair of photos. The size of the change depends on how much of the frame's edge is
  brighter than the centre.
- Whether the plan's level matches a real M Monochrom JPEG is still not checked (see 4.34).
- The placement assist predicts highlights from the live view. In the 12:26 and 12:42 photos
  it predicted q99.8 of 0.76 to 0.78 where sky and window clipped. Not changed here.

## Diagnostics

- `monoLivePair.centreMetering435` in the Monochrom sidecar: `revision`
  (`MONOCENTREMETER435`), `standardMeteringMode`, `active`, and `previewAeRegions` as
  `[x, y, w, h, weight]`.

## Checks

- **Unit tests:** `MonoCentreMetering435Test` (5):
  - Monochrom meters centre-weighted whatever the M9 switch says;
  - an explicit standard mode still wins in Monochrom;
  - M9 colour still follows its own switch;
  - the four-argument form matches the old rule outside Monochrom;
  - the Monochrom rule has its own revision.
- The existing `M9CentreMeteringTest` (3) passes unchanged.
- Tests were compiled against Android-style JSON stubs with checked `JSONException`, as on
  the device build.
- The stage patch replays cleanly on the 4.34 tree and reproduces the 4.35 fingerprint.
- **Installer check:** `patches/exactperf1a/package.py` requires `MONOCENTREMETER435` and
  `centreMetering435` in the app from 4.35 on.
- **Version:** 4.35-mono-centre-meter, version code 27435.
