# M9Cam 4.67 · Optional lamp warmth comparison

Based on the 4.66 test branch. The update keeps the same package and uses version code 27480. Pick M9 and Auto white balance. In the M9 settings beside the Kelvin table there are two controls.

- **Compare lamp warmth** is off by default. When on, it uses one RAW exposure for the full, half and zero extra warmth JPEGs if the lamp estimate contributes to Auto WB. The preview and the paired DNG use the full setting.
- **Lamp warmth** selects the amount for a single render. Start with Full (current), Half or No extra warmth. The choice is remembered while comparing. Turn comparison off to use it again. The selection applies to the M9 Auto preview and the white saved with the photo, including a paired DNG.

The selected save format stays in force. With JPEG or RAW + JPEG the single output has its usual name. With RAW only the comparison produces no JPEG. No extra RAW or flash exposure is requested. When the lamp term is absent or the white values coincide, there is one normal output. Manual WB and detected flash keep their previous treatment. Other renderers are unchanged.

| Comparison suffix | Added lamp warmth | Chart correction |
|---|---|---|
| A_FullWarmth | Current | On |
| B_HalfWarmth | Half in log space | On |
| C_NoExtraWarmth | None | On |

These letters have different meanings from 4.66. Both versions use the existing M9 colour profile, lens calibration, user exposure controls and sRGB. The new test changes only the two KEEP exponents. For the final scene neutral N, the chosen neutral is N × KEEP^(w × (1 − fraction)) separately for red and blue. Here w is the original lamp weight including colour, brightness and trust. Green stays at one. Half gives a geometric midpoint. Zero leaves the lamp estimate in the blend and removes its additional warmth.

For a useful comparison try an evenly lit face near a neutral target under a lamp, then repeat in mixed light. Standard saturation and contrast and Tungsten Guard off make comparison with the prior field review easier. Outdoor frames with no lamp contribution deliberately avoid duplicate files. No outdoor metering or tone changes are included.

When diagnostics are saved, see renderer.m9SceneWhite426.lampTest467 for the requested setting and reason. For active sets, renderer.m9LampTest467 lists the output names, neutrals, companion save results and elapsed times. Its projectionOnly466 entry records the earlier research candidate without applying it. The switch and single setting come from a frozen capture snapshot. Companion overrides are thread-local and cleared before any DNG handoff. Each JPEG is published independently, so a storage failure can leave a partial set.

[4.66 field findings](https://github.com/mwilliams455/M9Camera_refresh/blob/413deebdfed17e603e289f8caee421245fe8d18d/research/m9-native-auto/FIELD466.md)
