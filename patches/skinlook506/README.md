# M9Cam 5.06 · M10-R skin, reds and greens as a real M10-R records them

Based on 5.05. Version code 27519. New switch, **on by default**: **Skin and greens like a real M10-R**
(`pref_m10r_skin_look506`, M10-R settings, Advanced, Diagnostics and comparisons). M9 and Monochrom are not touched.

## Why

M10-R mode turns the phone's RAW into the values an M10-R's sensor would give, through Leica's own colour matrix, and
then develops them as the camera does. That treats the M10-R as if its sensor followed its matrix exactly. No sensor
does, and what is left over is part of the camera's colour. Two photos of colour charts taken with a real M10-R show
how much:

| Chart | Light | Reference |
|---|---|---|
| SpyderCHECKR 48 | sunlight | published values |
| ColorChecker Digital SG, the 96 inner patches | LED light, about 5000 K | published values |

Average distance to the real M10-R (CIEDE2000), over both charts. For *now*, each colour was left out of the fit
before it was predicted:

| Colours | 5.05 | now |
|---|---|---|
| Skin | 2.3 | 1.8 |
| Reds | 2.0 | 1.8 |
| Greens | 3.2 | 2.3 |
| All | 2.3 | 2.0 |

The rest is patches that differ from their published values, light that is not quite what it is taken for, and colours that
look alike to the table but not to the camera. The greys alone, which need no correction, are 1.2 apart on the LED chart.

## What it does (`M10RSKINLOOK506`)

After demosaicing, before colour, each pixel's share of red and of blue, in white-balanced M10-R sensor values, picks
a place in a 67 x 67 table. The table says how far the real camera's red, green and blue lie from the matrix's; that
much, times the pixel's brightness, is added.

| Colour | Change |
|---|---|
| Light skin | hue 3.2 degrees towards red, 3% quieter |
| Deeper skin | 2.7 degrees, 4% quieter |
| Leaf green | 12% quieter |
| Teal | 4.9 degrees, 17% quieter |
| Reds | next to nothing |
| Yellows, blues, greys | none |

- **Only where both charts agree.** They contradict each other about the strength of yellows (-8% and +10%) and the hue of
  purples (+7 and 0 degrees), and find little in blues, so the table is zero there and rises smoothly into the skin, red,
  green and cyan range. Greys sit exactly on an entry of zeros.
- **The camera's difference, not the phone's.** It is the same for every phone and lens. The phone's own colour error is a
  separate matter and is not part of this.
- **It fades out** as green nears the brightest grey the RAW holds (0.80 to 0.97) and in the deepest shadows (0.0005 to
  0.003), where the shares of red and blue mean little.
- **Photo, viewfinder, RAW.** One-pass and band photos, the viewfinder, the look inside the RAW, and the preview of a RAW saved
  without a JPEG. The RAW's samples are not touched: the look is in its profile, whose name then ends in "skin".
- **Not the exposure meter.** Exposure and white balance are as in 5.05.
- The photo's JSON says `skinLook506 {revision, applied, table}`. The setting is the one at the shutter press.

With the switch off, every photo is the same as in 5.05.

The table holds measurements only. No camera profile was used, and the chart photos themselves are not in this
repository. Radial basis functions over the two charts' 48 and 96 patches, width 0.5 in log ratios, ridge 0.1, LED
chart at half weight; Lab hue ramps 20 to 42 and 72 to 92 degrees around skin and reds, 98 to 120 and 222 to 245
around greens and cyans. Over every possible share the result stays one-to-one (area factor 0.12 to 2.5) and
brightness changes by -0.8% to +7%.

## Checks

- `host/exact506.cpp`: the native step against its definition in double precision, by every way in, with calls it has to
  refuse. x86-64, address and thread sanitizers, ARM64. Within 0.6 of a RAW code, plus rounding where a large change
  meets a small green.
- `patches/onepass496/host/exact496.cpp -DM10R_SKIN506`: one-pass photos with the step against the bands.
- `M10RSkinLook506Test`: the table against the fit's own numbers, greys, white and black, another RAW scale, the switch and
  where it is stored, the viewfinder's key.
- Golden render: all 26 older M10-R pictures and the 12 meter and live-view grids are the same with the switch off. Nine
  new pictures and six live-view grids pin it on. `M10RSkinRoutes506` compares 3,260 colours: viewfinder equal to the
  photo, RAW look within 1 code of 255, with the look and without. The meter's grids are the same either way.
- Four of the user's own RAWs, rendered on the host: identical by both photo routes, and like the separate prototype the
  look was judged on in 99.97% of pixels to 1 code; the rest are blown coloured lights.
- Time: 0.28 s of processor time for 50 MP on one host core, shared by up to eight threads.
