# SLIDERS552: two sliders for the fine-tuning (5.52)

The M9+'s white balance fine-tuning had a dot on a colour grid, with buttons for single steps. It now has two sliders: one from cooler to warmer, one from greener to pinker. Each can be moved without moving the other, and the finger no longer covers the place it is aiming for. **Only the panel changes.** The steps, what they do to a picture, where they are stored and where the panel opens from are those of 5.51, so steps that were set before are still there.

- Nine steps each way, with a mark at zero. The line of each slider runs from the colour of one end to that of the other.
- The number of steps stands above each slider, between the words for its ends.
- Taking hold of the white knob moves nothing; a tap elsewhere on the line goes there.
- The arrow keys of a keyboard and a screen reader move one step at a time. A screen reader says the slider's name and, for example, "Warmer 2".
- **Reset** takes both back to zero and can be tapped only if there is something to take back. **Done** closes the panel.
- The colours keep their sides in languages that are written from right to left.
- At the largest text size and on a narrow screen the panel grows upwards; nothing is cut off.

The sliders are the platform's own, which brings the keys, the screen reader and the phone's edge gestures with it.

## Also

- A report of the controls' new size that arrives after the panel has closed is ignored.

## Tests

`FineTune551Test` is rewritten for the sliders (ten tests: both directions by finger, reset, taking hold, keys and the ends, screen reader, colours at their ends, nothing cut off at two text sizes and on a small screen, the place of the controls, right-to-left languages). `RendererSwitchLifecycleTest` uses the sliders in the camera itself and adds the late size report. The whole suite in one process: 2,749 tests. 45 faults planted one at a time in the panel, in where the camera opens and closes it and in the settings that lead to it are all caught. No picture code changes, so the reference pictures are those of 5.51.
