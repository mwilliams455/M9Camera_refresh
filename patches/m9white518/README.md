# 5.18: M9 white balance

Two faults of M9 mode's white balance. Neither has a switch. M10-R, Monochrom and a white measured on a spot are untouched.

## 1. Presets and Kelvin values (`M9PRESETLIGHT518`)

**The fault.** On Tungsten, white paper under a 2700 K household lamp came out with 18 to 20 % too little red and 17 % too much blue.

- The phone's RAW was converted as if the scene were lit by the chosen white, not by the light that was there.
- The chosen white was turned into a phone colour through the phone's own calibration. The test phone's reads that lamp as 3600 K,
  green of the line. The learned tint (`M9PHONETINT422`) took away the green, not the wrong temperature.

Correcting the first alone, as 5.14 did for M10-R, would have made it worse here (33 % too much blue).

**The rule.** On an M9 a preset changes only the channel gains (`research/detail1a/WB_GAIN_AND_MAPPING.md`). So now:

- The RAW is converted as on Auto, for the phone's own automatic white. The chart correction, the tungsten guard and the yellow lift
  follow that light too.
- The gains differ from Auto's by as much as the M9's white for the preset differs from its white for the real light.
- The real light is the phone's white read through the lens's measured translation, the one M10-R mode uses (`WHITE485`). On a lens
  without one it is the phone's reading less its green or magenta lean: the learned one, or this frame's until that is known.

| White paper, difference from neutral (red / blue) | 5.17 | Measured lens | Any other lens, tint learned |
|---|---|---|---|
| Lamp, sheet 1, Tungsten | -20 % / +17 % | -1 % / -6 % | -16 % / +9 % |
| Lamp, sheet 2, Tungsten | -18 % / +17 % | +2 % / -6 % | -14 % / +9 % |

Daylight, Cloudy and Shade under a lamp come out somewhat warmer than before, and Daylight in low winter sun too: that light is well
below 5000 K. On other phones the improvement is smaller, because nobody has measured how far their calibration is off.

**The viewfinder and the camera.** The phone's automatic white has to keep measuring under a preset, so on cameras whose viewfinder
colours the app undoes itself, the preset is no longer set on the camera. The viewfinder holds its light until it moves by 1 %, and a
record that does not confirm automatic white does not replace a better one for five seconds, as in 5.14. Other cameras get the preset
as before, and so does every photo whose record has no phone white.

**Highlights.** The renderer clips in a common space whose white is the frame's white. The conversion is re-centred on the colour that
ends up grey, so a clipped sun is white on every preset.

## 2. A limit on lamp readings (`M9LAMPCEILING518`)

**The fault.** M9 Auto reads the light of a dim scene from the photo itself, from what looks grey. In a room with a lamp and a second,
cooler light, a beige sofa passed for grey under a much warmer lamp: 75 mired warmer than the phone's reading. The white moved 18 %
towards blue, and a face lost half its colour (chroma 10 to 11 on the lit cheek, 21 with the phone's white).

**The limit.** Since 4.25 a reading has had to be warmer than the phone's, but it could be warmer by any amount. No earlier reading was
warmer by more than 43 mired, in 12 lamp-lit RAWs and the photos recorded since, and the one that could be held against white paper was
right to 1 %. A reading further than 45 mired from the phone's now counts as 45, along the line between the two. Below that nothing changes, and the white moves smoothly through the limit, so it cannot make the viewfinder flicker.

In that photo the white becomes 0.542 / 0.420 instead of 0.613 / 0.369, and the cheek's chroma about 18. That is computed from its record
and JPEG; its RAW was not at hand.

`m9LampWhite419.selfCheck425` in the JSON records `ceilingMired` and `believed` (1: the whole reading counted).

## Checks

- `M9PresetLight518Test` (15): every preset is Auto's picture with other gains; grey is grey and fills the common white; paper under a
  lamp; both kinds of other lens; no phone white, or an unusable light: exactly as before; the photo and its RAW take their own record's
  light; what the viewfinder holds; what is asked of the camera.
- `M9LampCeiling518Test` (5): the photo above, five right readings unchanged, the smooth passage.
- `M10RLensReading518Test` (2): the measured lens's numbers come from the shipped registry.
- `M9WhiteBalance415Test` now runs the viewfinder, photo and RAW comparison with the phone's white off and on.
- Golden renders: the 38 earlier M9 and Monochrom pictures are bit-identical. Four new ones are on Tungsten, Daylight and Shade, one with a
  clipped sun.

JSON: `m9PresetLight518` has the phone's white, the light and where it came from, the chosen white, the gains over Auto and the grey.
