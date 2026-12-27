# SKINDEFAULT520: the M10-R skin look is off by default (5.20)

`M10RSKINLOOK506` (5.06, `patches/skinlook506`) makes skin a little redder and calmer and greens quieter in M10-R mode, as two chart photos
from a real M10-R show. It was on by default. From 5.20 it is off by default and its switch stays: **M10-R settings, Advanced, Diagnostics
and comparisons, "Skin and greens like a real M10-R"**. Nothing else changes: with the switch on, the picture is that of 5.19.

## Why

The person who uses the app compared a face in a lamp-lit room, one RAW developed both ways, and the one without the look was closer to
life. Measurements agree, or do not object. A colour card was photographed in the same light with the test phone and a Leica SL3, and the
finished photos compared by hue:

| Mean hue error against the SL3's JPEG | With the look | Without |
|---|---|---|
| Daylight, peach and brown | 6.6 degrees | 6.7 |
| Daylight, peach and brown, with `M10RPHONECOLOUR519` | 6.8 | 6.0 |
| Daylight, strength of the two greens | 31 to 34 % too weak | 19 to 23 % too weak |
| Lamp, peach and brown | 5.2 | 8.5 |
| Lamp, all twelve colours | 9.5 | 9.4 |

Under the lamp the look does bring peach and brown nearer to the SL3. That is one card, and the SL3 is another Leica whose skin-like colours
come out 8 to 17 % stronger under that lamp than in daylight, so the face decided.

The look is still what the charts say a real M10-R does. Someone who wants that switches it on.

## No correction for lamps

`M10RPHONECOLOUR519` fades to nothing under lamps, and stays so. Numbers of its own for a lamp were fitted from the pair above (mean error
4.9 to 0.9 in the linear colours) and tried on the same face at full and half strength, with and without the look, and once with the SL3's
daylight colours as the aim. The card improved every time and the face got worse: its redness (a\*) went from 12.7 to between 14.5 and 16.4,
most of it on nose, cheek and jaw. Not built.

## The switch has a new name inside

Opening the settings screen stores every switch as it stands. A phone that had 5.06 to 5.19 therefore holds "on" for the old name even if
nobody touched the switch, and a new default would never arrive. The key is now `pref_m10r_skin_look506_v520`; the old one is not read any more.
Somebody who had switched it on by hand has to do so again.

## Checks

- `M10RSkinLook506Test`: off when untouched, also with "on" stored under the old name; a photo keeps the setting of its press; the settings
  screen and the code have the same default.
- Golden render: the 60 pins of 5.19 have the switch where it was then and are unchanged. Five `skin520` cases leave it alone. The chart and the
  lamp-lit chart must equal the pins from before 5.06; the phone's colours of 5.19 must work without the look and still do nothing under
  a lamp. The untouched viewfinder equals the pins from before 5.06 as well.
