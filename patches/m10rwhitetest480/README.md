# M9Cam 4.80 · M10-R white balance test: one RAW, up to three JPEGs

Based on 4.79 (the queue keep-alive). Version code 27493. A new switch, off by default, saves up to
two extra JPEGs of each M10-R Auto photo, rendered from the same RAW with only the white changed.
With the switch off, photos, DNGs and live view are identical to 4.79.

This is the white balance test first built as a separate 4.79 on 4.78. That build put the switch on
the M9 settings screen only, so it could not be found in M10-R mode, which shows its own screen
(`preferences_m10r.xml`). Here the switch is on the M10-R screen, directly under Save diagnostic
files, and not on the M9 screen. The two 4.79 builds shared a version number; this one keeps a
single version line on top of the queue keep-alive 4.79.

## Why

Two faults in the port, set against the real M10-R:

- **Lamp light stays orange.** A real M10-R in Auto renders household lamp light about neutral.
  Shutterbug's M10-R chart under a very warm lamp, Auto white balance as shot, has greys from
  neutral to slightly cool (`docs/notes/LEICA_REFERENCE_CHARTS.md`); Camera Raw reads its white as
  2,450 K, about 2,620 K on Leica's own scale. The ported selector's search ends at 2,856 K, and
  4.53 goes further, down to 2,500 K, only on strong white-surface evidence. In M10rCamera's
  tungsten test the selector stopped at 2,917 K and a white duvet came out at b\* +12 to +16. With
  no white surface, the 4.64 preset answer is warmer still.
- **The 1.60 tint fix is off.** On this phone the selector's white leaned 0.003 to 0.005 uv green
  of the phone's own white, so whites came out magenta (a\* +1 to +4, up to +7). M10rCamera 1.60
  took the tint from the phone's white and that resolved it. 4.49 switched the fix off for Auto; no
  later stage measured the tint again.

Both are app logic. Neither is recovered Leica firmware behaviour.

## Use

In M10-R mode: Settings, Advanced, Diagnostics and comparisons, **M10-R white balance test
(A, B, C)**, directly under Save diagnostic files. Then M10-R, Auto white balance, JPEG or
RAW + JPEG, single shots.

| File | White |
|---|---|
| `IMG_….jpg` (A) | As before: the selector and the 4.52 to 4.58 steps. The DNG keeps this white. |
| `IMG_…_B_PhoneTint.jpg` | A's colour temperature, the tint (green to magenta) of the phone's own white for the frame. |
| `IMG_…_C_LampNeutral.jpg` | B, but in a dim lamp-lit scene the temperature follows the phone's white towards neutral. |

Compare A with B for tint, B with C for lamp warmth.

## Rules

Both whites are solved on A's calibrated camera model, with the phone's white
(`SENSOR_NEUTRAL_COLOR_POINT`) through the same phone-to-M10-R translation, as 4.58 does.

- **B:** A's temperature on the Leica locus, the phone white's tint. The 1.60 rule without its
  12 mired temperature cap.
- **C:** B's tint. The temperature moves from A's towards the phone's white by
  lamp weight × dim weight of the difference:
  - lamp weight: 0 for a phone white of 3,500 K or cooler, 1 from 3,000 K, linear in mired;
  - dim weight: 1 up to EV100 8, 0 from EV100 10 and when the exposure is unknown;
  - only when the phone's white is warmer than A's, so C is never cooler than A;
  - never past 2,500 K, the selector's own warm limit.

  M10rCamera measured the phone's white against white surfaces in the RAW under tungsten: they
  agreed within 0.04 stop. That is why the phone's white is the target.

Checks on the documented cases:

| Case | A | Phone | C |
|---|---|---|---|
| M10rCamera tungsten duvet, EV100 about 5 | 2,917 K | about 2,450 K | 2,500 K (the limit) |
| M10rCamera 18:14, selector 18 mired warmer than the phone | | cooler than A | A's temperature |
| 4.58 sofa room, EV100 5.19 | 4,333 K | 3,460 K | at most 5 mired warmer than A |
| Daylight, any phone white above 3,500 K or EV100 10 and up | | | A's temperature |

## When no extra is saved

- B's white equals A's (within 1 mired and 0.0005 uv): no B. C's equals B's: no C.
- A did not come from the selector: the phone-white fallback, manual white balance, a locked
  white. Then B and C would equal A.
- DNG-only output, the replay benchmark, other renderers.
- A solved white that misses its target by more than 2 mired or 0.002 uv (`INVALID_SOLVE`).

If an extra fails to save, the photo and its DNG are kept and a message says the test is incomplete.

## Cost

Each extra is a full render of the RAW, one after the other after A is published. With the switch
on, the overlapped JPEG hand-off for 50 MP shots is off for these photos, so a shot takes up to
three times as long to save and the next can wait. The phone's gallery shows the extras as separate
photos.

## Sidecar

`rendererDiagnostics.m10rPhotoWhiteBalance.whiteTest480`: revision `M10R_WHITETEST480`, status
(`PLANNED`, `NO_EXTRAS`, `NO_PHONE_WHITE`, `CHECK_UNAVAILABLE`), EV100, A's Kelvin, mired, tint and
neutral, the phone's neutral, Kelvin, mired and tint, both weights, the B and C targets, each
solved Kelvin, mired, tint and neutral with its status (`SOLVED`, `SAME_AS_A`, `SAME_AS_B`,
`INVALID_SOLVE`), and the saved file names (`B_PhoneTint`, `C_LampNeutral`) or a failure. Tint is
positive on the magenta side. The extras have no sidecar of their own.

## What to photograph

- A room lit only by household lamps, with a white object (paper, a duvet, a door).
- The same room without anything white in frame.
- A warm LED room.
- A mixed room: lamps plus a TV, window or kitchen light. C should not turn the cooler-lit parts blue.
- Daylight and shade. Only B should appear; it shows whether the green lean is still there.

Keep the sidecars: the phone and A tints in each record measure the tint fault directly.

## Not verified

Not tried on the phone. The JVM tests cover the rules, names, the switch and the per-thread
hand-off; the renders themselves are the same M10-R render as A with a different white. Neither
rule has been compared with a real M10-R in the same scene. C trusts the phone's white, which in
mixed light leans to the lamp.

## Tests

`M10RWhiteTest480Test`, 13 tests: the lamp and dim weights, the documented cases, distinct-white
checks, file names, the shutter switch (M10-R only), the plan hand-off from the photo's own render,
a stale plan discarded at the next photo, nested and failed extra renders always clearing, and the
sidecar record.

`M10RWhiteTestMenu480Test`, 2 tests: the M10-R settings screen has the switch directly after Save
diagnostic files, and the M9 screen does not have it. Packaging also checks the packaged M10-R
screen for the switch.
