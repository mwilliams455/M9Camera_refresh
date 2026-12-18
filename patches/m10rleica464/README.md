# M10-R Auto white balance: the selector's own answer 4.64

Built on 4.62 (it includes the 4.60–4.62 diagnostics; 4.63 is not included). It only acts in the app's own M10-R Auto, on a phone with a registered phone-to-M10-R translation.

## Why

Until 4.63 the ported M10-R selector controlled the photo only when it returned a strict candidate: a measured white, the same answer for every IR state, both searches agreeing, and brightness inside the recorded range. Otherwise the photo used the phone's white. So in those scenes the photo had neither Leica's white nor Leica's look. The selector does have an answer in most of those cases. The real camera always picks one, including its preset class points when it finds no white.

## Rule

When the strict trial declines, the same selector runs again and its answer is kept:

1. Preset-only IR states count. These are Leica's configured fallback and the preset class points that have no measured class.
2. The unknown IR input is handled as before. The app picks the IR state whose gains are closest to all the others (the existing minimax), now with every valid state included.
3. A cycle between two or more whites resolves to the vote with more measured weight, then more total weight, then the cooler grid position. The two searches resolve the same way.
4. Brightness outside the recorded range is held at its edge: -377 when dim, the 14.97 EV value when bright. Between 11.55 and 12.49 EV it uses the 4.56 centre sample. The colour conversion is held at A or D75, as the strict trial does.
5. A missing exposure, missing or invalid source data, or no IR state with three positive gains keeps the strict result. The photo then uses the phone's white with the 4.59 limit, as before.

A strict candidate is never changed. The answer then takes the same checks and later steps as a strict one: the target gain round trip, the 4.53 warm check below A, and the 4.52, 4.54, 4.55 and 4.58 steps. 4.55 keeps an answer that has no measured class unchanged.

## Only with a registered translation

A replay of 19 photos from one phone compared three phone-to-M10-R translations:

| Translation | Strict candidates | Measured white found |
|---|---|---|
| Registered peer profile | 14 of 19 | 17 of 19 |
| Unscaled camera matrices (unregistered phones) | 0 of 19 | 4 of 19, none usable |
| Option C, per frame from the phone's neutral | 15 of 19 (14 of 19, see the 4.65 correction below) | 17 of 19 |

Through the unscaled matrices the selector almost never finds a white. Its answer is then mostly a preset point that depends only on brightness: 5,845 K for all 10 daylight scenes. Lamp-lit rooms that the registered profile puts at 3,100 to 3,700 K came out at 4,900 to 5,200 K. So 4.64 does nothing on the unregistered route. Those phones keep the phone's white, and live view applies the same rule. Option C would cover any phone. But it sets the translation from the phone's own white, which pulls lamp scenes towards neutral (3,655 K to 4,012 K, 3,337 K to 3,755 K in the replay). It is not used here.

Correction (4.65): this Option C replay read `rendererDiagnostics.sourceSensorNeutral` as the phone's white. That field is the white the app chose, which differs from the phone's own white (`m10rWhiteBalanceProbe1D.sourceSensorNeutral`) for 9 of the 19 photos. With the phone's own white, Option C has 14 of 19 strict candidates and 17 of 19 measured whites. The lamp-room figures above are in each translation's own Kelvin, which is not an image measure. Seen through one fixed translation, Option C's whites in those two rooms are 3 to 8 mired bluer than the registered profile's, not more neutral. See patches/m10rautocal465/README.md.

## Replay with the registered profile

The selector's answer is shown before the later steps:

| Photo | Strict | White used then | 4.64 |
|---|---|---|---|
| 10:46:07, EV 8.7 | white depends on IR (76 of 106 states preset-only) | 5,829 K (phone) | 5,774 K |
| 10:51:19, EV 11.2 | cycle 6,169 / 6,303 K | 5,564 K (phone) | 6,303 K; neighbouring shots 6,395 to 6,443 K |
| 11:13:38, EV 12.3 | daylight gap unstable | 5,408 K (phone) | 6,169 K |
| 15:51:42 dusk | no measured white (106 of 106 preset-only) | 18,759 K (phone; 4.59 limits it to about 7,504 K) | 6,664 K |
| 15:53:35 dusk | no measured white (106 of 106 preset-only) | 15,665 K (phone; 4.59 limits it to about 7,504 K) | 6,723 K |

The other 14 photos have strict candidates and don't change. On synthetic scenes the new answer took 2 to 16 ms on a desktop.

## Diagnostics

The selector trial and the photo decision record leica464, and so does the live view's grid check:

| Field | Meaning |
|---|---|
| revision | M10R_LEICA464 |
| applied | true when this answer replaced the strict result |
| replacedStatus, replacedReason | the strict status and reason it replaced |
| p36, brightness | the brightness input and its source: EXPOSURE_FIT, EXTRAPOLATED_EXPOSURE_FIT, DAYLIGHT_GAP_CENTRE, DIM_EDGE or BRIGHT_EDGE |
| irStates, validIrStates, presetOnlyIrStates | IR states tried, states with an answer, and states resting only on preset points |
| startsAgreed, cycles, heldAtEdge | search agreement, cycle members in Kelvin, and A or D75 when the answer lies beyond the grid |
| reason | why it did not apply, when it did not |

## Tests

M10RLeica464Test (11) uses synthetic scenes through a camera with the M10-R's own matrices and the shipped selector tables. It checks that:

- a strict candidate is untouched;
- a scene with no white gets the preset answer, the same under daylight and lamp light;
- the brightness edges are applied;
- out-of-range brightness still gets an answer;
- missing exposure, a missing colour model or invalid input keep the strict result without throwing;
- with every IR state measured, the new IR pick equals the strict one;
- only a non-unity translation counts as registered;
- the photo takes an unmeasured white only from this answer.

## Not verified

None of this has been compared with a real M10-R. It follows from the ported selector, not from a camera test. In particular:

- With no white surface in frame, the answer is the preset for that brightness, whatever the light. Under a lamp that renders strongly orange. The ported selector says a real M10-R does the same, but that hasn't been checked on a camera.
- The later steps, and the round trip of each new answer through the renderer, were not replayed on these photos. A failed round trip falls back to the 4.59 phone white, and the decision record shows it.
- Live view timing hasn't been measured on the phone.

Useful checks: dusk with and without a white surface in frame, a lamp-lit room with no white surface, a bright midday scene, and the photo against the live view in each.
